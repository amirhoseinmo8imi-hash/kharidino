package com.kharidino.app

import android.content.Intent
import android.os.Bundle
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import coil.compose.AsyncImage
import com.kharidino.app.api.ApiClient
import com.kharidino.app.api.Category
import com.kharidino.app.api.CartResponse
import com.kharidino.app.api.Product
import com.kharidino.app.api.KHARIDINO_BASE_URL
import kotlinx.coroutines.launch
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning

private val Ink = Color(0xFF101828)
private val Muted = Color(0xFF667085)
private val Brand = Color(0xFF2563EB)
private val Canvas = Color(0xFFF5F7FB)
private val Surface = Color.White
private val Mint = Color(0xFFDCFCE7)

class NativeHomeActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = android.graphics.Color.rgb(245, 247, 251)
        window.navigationBarColor = android.graphics.Color.rgb(255, 255, 255)
        window.decorView.systemUiVisibility = android.view.View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
        setContent { MaterialTheme(colorScheme = lightColorScheme(primary = Brand, background = Canvas, surface = Surface)) {
            KharidinoApp()
        } }
    }
}

private enum class MainTab(val label: String) {
    HOME("خانه"), CATEGORIES("دسته‌ها"), SEARCH("جست‌وجو"), CART("سبد"), ACCOUNT("حساب")
}

@Composable
private fun KharidinoApp() {
    var tab by remember { mutableStateOf(MainTab.HOME) }
    var query by remember { mutableStateOf("") }
    var selectedCategory by remember { mutableStateOf<Int?>(null) }
    var categories by remember { mutableStateOf<List<Category>>(emptyList()) }
    var products by remember { mutableStateOf<List<Product>>(emptyList()) }
    var selectedProduct by remember { mutableStateOf<Product?>(null) }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }
    var cartCount by remember { mutableIntStateOf(0) }
    var cart by remember { mutableStateOf<CartResponse?>(null) }
    var cartError by remember { mutableStateOf<String?>(null) }
    var barcodeMessage by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    val barcodeScanner = remember(context) { GmsBarcodeScanning.getClient(context) }

    fun startBarcodeScan() {
        barcodeScanner.startScan()
            .addOnSuccessListener { barcode ->
                val code = barcode.rawValue?.trim().orEmpty()
                if (code.isNotBlank()) scope.launch {
                    barcodeMessage = "بارکد: $code\nدر حال جست‌وجو..."
                    try {
                        val result = ApiClient.service.barcodeLookup(code)
                        val found = result["found"] == true
                        val product = result["product"] as? Map<*, *>
                        val name = product?.get("name")?.toString() ?: result["name"]?.toString()
                        barcodeMessage = if (found) "بارکد: $code\n${name ?: "محصول پیدا شد"}\nاطلاعات از کاتالوگ خریدینو دریافت شد."
                            else result["message"]?.toString() ?: "این بارکد در کاتالوگ پیدا نشد. برای ثبت کالا ابتدا وارد حساب شو."
                    } catch (_: Exception) {
                        barcodeMessage = "بارکد $code خوانده شد، اما اتصال به کاتالوگ برقرار نشد. دوباره تلاش کن."
                    }
                }
            }
            .addOnCanceledListener { }
            .addOnFailureListener { barcodeMessage = "اسکن بارکد انجام نشد. سرویس اسکن گوگل را بررسی کن." }
    }

    fun refreshCart() {
        scope.launch {
            try { cart = ApiClient.service.cart(); cartCount = cart?.count ?: 0; cartError = null }
            catch (_: Exception) { cartError = "دریافت سبد خرید ممکن نشد. اتصال را بررسی کن." }
        }
    }

    fun addToCart(product: Product) {
        scope.launch {
            try { cart = ApiClient.service.addCartItem(product.id); cartCount = cart?.count ?: 0; tab = MainTab.CART }
            catch (_: Exception) { cartError = "افزودن کالا به سبد خرید انجام نشد." }
        }
    }

    fun updateCartItem(productId: Int, quantity: Int) {
        scope.launch {
            try { cart = ApiClient.service.updateCartItem(productId, com.kharidino.app.api.QuantityPayload(quantity)); cartCount = cart?.count ?: 0; cartError = null }
            catch (_: Exception) { cartError = "به‌روزرسانی تعداد کالا انجام نشد." }
        }
    }

    fun loadCatalog(search: String = query, category: Int? = selectedCategory) {
        scope.launch {
            loading = true
            error = null
            try {
                if (categories.isEmpty()) categories = ApiClient.service.categories().items
                val result = if (search.isNotBlank()) ApiClient.service.search(search).items
                    else ApiClient.service.products(categoryId = category, limit = 30, offset = 0).items
                products = result
            } catch (e: Exception) {
                error = "ارتباط با فروشگاه برقرار نشد. دوباره تلاش کن."
            } finally { loading = false }
        }
    }

    LaunchedEffect(Unit) { loadCatalog(); refreshCart() }

    Scaffold(
        containerColor = Canvas,
        bottomBar = {
            NavigationBar(containerColor = Surface, tonalElevation = 8.dp) {
                MainTab.entries.forEach { item ->
                    NavigationBarItem(
                        selected = tab == item,
                        onClick = {
                            tab = item
                            if (item == MainTab.HOME || item == MainTab.CATEGORIES) loadCatalog()
                        },
                        icon = {
                            Icon(when (item) {
                                MainTab.HOME -> Icons.Default.Home
                                MainTab.CATEGORIES -> Icons.Default.Category
                                MainTab.SEARCH -> Icons.Default.Search
                                MainTab.CART -> Icons.Default.ShoppingBag
                                MainTab.ACCOUNT -> Icons.Default.Person
                            }, contentDescription = item.label)
                        },
                        label = { Text(item.label, fontSize = 11.sp) },
                        colors = NavigationBarItemDefaults.colors(selectedIconColor = Brand, selectedTextColor = Brand, indicatorColor = Color(0xFFEAF1FF))
                    )
                }
            }
        }
    ) { padding ->
        when (tab) {
            MainTab.CART -> CartScreen(Modifier.padding(padding), cart, cartError, { refreshCart() }, { id, qty -> updateCartItem(id, qty) }, { id -> updateCartItem(id, 0) })
            MainTab.HOME -> HomeScreen(
                Modifier.padding(padding), categories, products, loading, error,
                onSearch = { tab = MainTab.SEARCH },
                onCategory = { id -> selectedCategory = id; loadCatalog(category = id) },
                onProduct = { selectedProduct = it },
                onRetry = { loadCatalog() },
                cartCount = cartCount,
                onCart = { tab = MainTab.CART; refreshCart() },
                onScan = { startBarcodeScan() }
            )
            MainTab.CATEGORIES -> CategoryScreen(
                Modifier.padding(padding), categories,
                onCategory = { id -> selectedCategory = id; loadCatalog(category = id); tab = MainTab.HOME }
            )
            MainTab.SEARCH -> SearchScreen(
                Modifier.padding(padding), query, products, loading, error,
                onQuery = { query = it },
                onSearch = { loadCatalog(search = query, category = null) },
                onProduct = { selectedProduct = it },
                onRetry = { loadCatalog(search = query, category = null) }
            )
            MainTab.ACCOUNT -> AccountScreen(Modifier.padding(padding), onOpen = { route -> openPortal(context, route) })
        }
    }

    barcodeMessage?.let { message ->
        AlertDialog(onDismissRequest = { barcodeMessage = null }, title = { Text("نتیجه اسکن بارکد") }, text = { Text(message) }, confirmButton = { TextButton(onClick = { barcodeMessage = null }) { Text("متوجه شدم") } })
    }

    selectedProduct?.let { product ->
        ProductDialog(product = product, onDismiss = { selectedProduct = null }, onAdd = {
            openPortal(context, "product/${product.id}")
            selectedProduct = null
        })
    }
}

private fun openPortal(context: android.content.Context, path: String) {
    context.startActivity(Intent(context, PortalActivity::class.java).putExtra("path", path))
}

@Composable
private fun HomeScreen(
    modifier: Modifier, categories: List<Category>, products: List<Product>, loading: Boolean,
    error: String?, onSearch: () -> Unit, onCategory: (Int) -> Unit, onProduct: (Product) -> Unit,
    onRetry: () -> Unit, cartCount: Int, onCart: () -> Unit, onScan: () -> Unit
) {
    LazyColumn(modifier.fillMaxSize(), contentPadding = PaddingValues(bottom = 20.dp)) {
        item {
            Column(Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Color(0xFF102A56), Color(0xFF2563EB), Color(0xFF38BDF8)))).padding(horizontal = 20.dp, vertical = 22.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                    Column {
                        Text("خریدینو", color = Color.White, fontSize = 27.sp, fontWeight = FontWeight.ExtraBold)
                        Text("مقایسه قیمت، خرید هوشمند", color = Color(0xFFDCEBFF), fontSize = 12.sp)
                    }
                    BadgedBox(badge = { if (cartCount > 0) Badge { Text(cartCount.toString()) } }) {
                        IconButton(onClick = onCart) { Icon(Icons.Default.ShoppingBag, null, tint = Color.White) }
                    }
                }
                Spacer(Modifier.height(22.dp))
                Text("هوشمندانه‌تر انتخاب کن", color = Color.White, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                Text("محصولت رو پیدا کن و قیمت فروشگاه‌ها رو مقایسه کن", color = Color(0xFFE5F0FF), fontSize = 13.sp)
                Spacer(Modifier.height(18.dp))
                Surface(shape = RoundedCornerShape(17.dp), color = Color.White, modifier = Modifier.fillMaxWidth().clickable { onSearch() }) {
                    Row(Modifier.padding(horizontal = 15.dp, vertical = 15.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Search, null, tint = Brand)
                        Spacer(Modifier.width(10.dp))
                        Text("نام کالا، برند یا کد محصول را جست‌وجو کن", color = Muted, fontSize = 13.sp)
                    }
                }
            }
        }
        item {
            Row(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 18.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                FeatureTile("اسکن بارکد", "با دوربین گوشی", Icons.Default.QrCodeScanner, Modifier.weight(1f)) { onScan() }
                FeatureTile("قیمت فروشندگان", "مقایسه در صفحه محصول", Icons.Default.CompareArrows, Modifier.weight(1f)) { onSearch() }
            }
        }
        item {
            SectionTitle("دسته‌بندی‌ها", "مشاهده همه")
            Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                categories.take(5).forEach { category ->
                    Surface(color = Surface, shape = RoundedCornerShape(16.dp), shadowElevation = 1.dp,
                        modifier = Modifier.width(92.dp).clickable { onCategory(category.id) }) {
                        Column(Modifier.padding(vertical = 14.dp, horizontal = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                            Box(Modifier.size(38.dp).clip(CircleShape).background(Color(0xFFEAF1FF)), contentAlignment = Alignment.Center) {
                                Icon(Icons.Default.Category, null, tint = Brand)
                            }
                            Spacer(Modifier.height(7.dp))
                            Text(category.name, color = Ink, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        }
                    }
                }
            }
        }
        item { SectionTitle("پیشنهادهای فروشگاه", "به‌روز از کاتالوگ") }
        when {
            loading -> item { Box(Modifier.fillMaxWidth().padding(35.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator(color = Brand) } }
            error != null -> item { EmptyState(error, "تلاش دوباره", onRetry) }
            products.isEmpty() -> item { EmptyState("هنوز محصولی برای نمایش پیدا نشد.", "بارگذاری دوباره", onRetry) }
            else -> item {
                ProductGrid(products, onProduct)
            }
        }
    }
}

@Composable
private fun ProductGrid(products: List<Product>, onProduct: (Product) -> Unit) {
    Column(Modifier.fillMaxWidth().padding(horizontal = 14.dp)) {
        products.chunked(2).forEach { pair ->
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                pair.forEach { product ->
                    Box(Modifier.weight(1f)) {
                        ProductCard(product, onClick = { onProduct(product) })
                    }
                }
                if (pair.size == 1) Spacer(Modifier.weight(1f))
            }
            Spacer(Modifier.height(10.dp))
        }
    }
}

@Composable
private fun ProductCard(product: Product, onClick: () -> Unit) {
    Surface(shape = RoundedCornerShape(20.dp), color = Surface, shadowElevation = 1.dp, modifier = Modifier.fillMaxWidth().clickable(onClick = onClick)) {
        Column(Modifier.padding(11.dp)) {
            Box(Modifier.fillMaxWidth().height(132.dp).clip(RoundedCornerShape(14.dp)).background(Color(0xFFF4F6FA)), contentAlignment = Alignment.Center) {
                val image = product.image.let { if (it.startsWith("http")) it else KHARIDINO_BASE_URL.trimEnd('/') + it }
                if (product.image.isNotBlank()) AsyncImage(model = image, contentDescription = product.name, modifier = Modifier.fillMaxSize().padding(8.dp))
                else Icon(Icons.Default.Inventory2, null, tint = Color(0xFF98A2B3), modifier = Modifier.size(44.dp))
            }
            Spacer(Modifier.height(10.dp))
            Text(product.name, color = Ink, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, maxLines = 2, minLines = 2, overflow = TextOverflow.Ellipsis)
            Spacer(Modifier.height(6.dp))
            Text(if (product.price > 0) "%,d تومان".format(product.price) else "مشاهده قیمت‌ها", color = Brand, fontSize = 13.sp, fontWeight = FontWeight.Bold)
            Text(if (product.offers.isNotEmpty()) "${product.offers.size} فروشنده" else "جزئیات و مقایسه", color = Muted, fontSize = 10.sp)
        }
    }
}

@Composable
private fun FeatureTile(title: String, subtitle: String, icon: androidx.compose.ui.graphics.vector.ImageVector, modifier: Modifier, onClick: () -> Unit) {
    Surface(modifier.clickable(onClick = onClick), shape = RoundedCornerShape(18.dp), color = Surface, shadowElevation = 1.dp) {
        Row(Modifier.padding(13.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.size(40.dp).clip(RoundedCornerShape(13.dp)).background(Color(0xFFEAF1FF)), contentAlignment = Alignment.Center) { Icon(icon, null, tint = Brand) }
            Spacer(Modifier.width(9.dp))
            Column {
                Text(title, color = Ink, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                Text(subtitle, color = Muted, fontSize = 10.sp)
            }
        }
    }
}

@Composable
private fun SectionTitle(title: String, action: String) {
    Row(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 13.dp), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
        Text(title, color = Ink, fontWeight = FontWeight.Bold, fontSize = 17.sp)
        Text(action, color = Brand, fontSize = 11.sp)
    }
}

@Composable
private fun CategoryScreen(modifier: Modifier, categories: List<Category>, onCategory: (Int) -> Unit) {
    Column(modifier.fillMaxSize().padding(18.dp)) {
        Text("دسته‌بندی‌ها", color = Ink, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
        Text("دسته موردنظرت رو انتخاب کن", color = Muted, fontSize = 13.sp)
        Spacer(Modifier.height(16.dp))
        categories.forEach { category ->
            Surface(color = Surface, shape = RoundedCornerShape(16.dp), shadowElevation = 1.dp, modifier = Modifier.fillMaxWidth().padding(bottom = 9.dp).clickable { onCategory(category.id) }) {
                Row(Modifier.padding(15.dp), verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(42.dp).clip(CircleShape).background(Color(0xFFEAF1FF)), contentAlignment = Alignment.Center) { Icon(Icons.Default.Category, null, tint = Brand) }
                    Spacer(Modifier.width(12.dp))
                    Text(category.name, color = Ink, fontWeight = FontWeight.SemiBold, modifier = Modifier.weight(1f))
                    Icon(Icons.Default.ChevronLeft, null, tint = Muted)
                }
            }
        }
    }
}

@Composable
private fun SearchScreen(modifier: Modifier, query: String, products: List<Product>, loading: Boolean, error: String?,
                         onQuery: (String) -> Unit, onSearch: () -> Unit, onProduct: (Product) -> Unit, onRetry: () -> Unit) {
    Column(modifier.fillMaxSize().padding(16.dp)) {
        Text("جست‌وجوی کالا", color = Ink, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
        Text("نام، برند یا بارکد محصول را وارد کن", color = Muted, fontSize = 13.sp)
        Spacer(Modifier.height(15.dp))
        OutlinedTextField(value = query, onValueChange = onQuery, modifier = Modifier.fillMaxWidth(),
            placeholder = { Text("مثلاً گوشی سامسونگ یا 626...") }, leadingIcon = { Icon(Icons.Default.Search, null) },
            trailingIcon = { IconButton(onClick = onSearch) { Icon(Icons.Default.ArrowForward, null, tint = Brand) } },
            shape = RoundedCornerShape(16.dp), singleLine = true,
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { onSearch() }))
        Spacer(Modifier.height(12.dp))
        when {
            loading -> Box(Modifier.fillMaxWidth().padding(28.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator(color = Brand) }
            error != null -> EmptyState(error, "تلاش دوباره", onRetry)
            products.isEmpty() -> EmptyState("برای شروع، نام یا کد محصول را جست‌وجو کن.", "جست‌وجو", onSearch)
            else -> LazyColumn(verticalArrangement = Arrangement.spacedBy(9.dp)) {
                items(products.size) { i ->
                    val p = products[i]
                    Surface(color = Surface, shape = RoundedCornerShape(16.dp), shadowElevation = 1.dp, modifier = Modifier.fillMaxWidth().clickable { onProduct(p) }) {
                        Row(Modifier.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                            Box(Modifier.size(68.dp).clip(RoundedCornerShape(12.dp)).background(Color(0xFFF3F5F9)), contentAlignment = Alignment.Center) {
                                if (p.image.isNotBlank()) AsyncImage(model = if (p.image.startsWith("http")) p.image else KHARIDINO_BASE_URL.trimEnd('/') + p.image, contentDescription = p.name)
                                else Icon(Icons.Default.Inventory2, null, tint = Muted)
                            }
                            Spacer(Modifier.width(12.dp))
                            Column(Modifier.weight(1f)) {
                                Text(p.name, color = Ink, fontWeight = FontWeight.SemiBold, maxLines = 2)
                                Text(if (p.price > 0) "%,d تومان".format(p.price) else "قیمت و فروشندگان", color = Brand, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                            }
                            Icon(Icons.Default.ChevronLeft, null, tint = Muted)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun CartScreen(
    modifier: Modifier,
    cart: CartResponse?,
    error: String?,
    onRefresh: () -> Unit,
    onQuantity: (Int, Int) -> Unit,
    onRemove: (Int) -> Unit
) {
    Column(modifier.fillMaxSize().padding(16.dp)) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text("سبد خرید", color = Ink, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold, modifier = Modifier.weight(1f))
            IconButton(onClick = onRefresh) { Icon(Icons.Default.Refresh, "به‌روزرسانی", tint = Brand) }
        }
        error?.let { Text(it, color = Color(0xFFB42318), fontSize = 12.sp) }
        when {
            cart == null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator(color = Brand) }
            cart.items.isEmpty() -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Icon(Icons.Default.ShoppingBag, null, tint = Muted, modifier = Modifier.size(48.dp))
                    Text("سبد خرید خالی است", color = Ink, fontWeight = FontWeight.Bold)
                    Text("از فروشگاه کالا انتخاب کن.", color = Muted, fontSize = 12.sp)
                }
            }
            else -> {
                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    items(cart.items.size) { index ->
                        val item = cart.items[index]
                        Surface(color = Surface, shape = RoundedCornerShape(15.dp), shadowElevation = 1.dp) {
                            Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text(item.product.name, color = Ink, fontWeight = FontWeight.SemiBold, maxLines = 2)
                                    Text("%,d تومان".format(item.unit_price), color = Brand, fontSize = 12.sp)
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        IconButton(onClick = { onQuantity(item.product.id, item.quantity - 1) }) { Icon(Icons.Default.RemoveCircleOutline, null) }
                                        Text(item.quantity.toString(), color = Ink)
                                        IconButton(onClick = { onQuantity(item.product.id, item.quantity + 1) }) { Icon(Icons.Default.AddCircleOutline, null) }
                                        TextButton(onClick = { onRemove(item.product.id) }) { Text("حذف") }
                                    }
                                }
                                Text("%,d تومان".format(item.subtotal), color = Ink, fontWeight = FontWeight.Bold, fontSize = 11.sp)
                            }
                        }
                    }
                }
                Divider(Modifier.padding(vertical = 12.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("جمع کل", color = Ink, fontWeight = FontWeight.Bold)
                    Text("%,d تومان".format(cart.total), color = Brand, fontWeight = FontWeight.ExtraBold)
                }
                Spacer(Modifier.height(8.dp))
                Text("برای نهایی‌کردن سفارش، اطلاعات ارسال و پرداخت را در مرحله امن ثبت سفارش تکمیل کن.", color = Muted, fontSize = 11.sp)
            }
        }
    }
}

@Composable
private fun AccountScreen(modifier: Modifier, onOpen: (String) -> Unit) {
    var registerMode by remember { mutableStateOf(false) }
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var user by remember { mutableStateOf<com.kharidino.app.api.MobileUser?>(null) }
    var message by remember { mutableStateOf<String?>(null) }
    var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    LaunchedEffect(Unit) {
        try { user = ApiClient.service.session().user } catch (_: Exception) { }
    }
    Column(modifier.fillMaxSize().padding(20.dp)) {
        Text("حساب کاربری", color = Ink, fontSize = 24.sp, fontWeight = FontWeight.ExtraBold)
        Spacer(Modifier.height(16.dp))
        if (user == null) {
            Text(if (registerMode) "ساخت حساب خریدینو" else "ورود به خریدینو", color = Ink, fontWeight = FontWeight.Bold, fontSize = 18.sp)
            if (registerMode) {
                OutlinedTextField(value = name, onValueChange = { name = it }, label = { Text("نام و نام خانوادگی") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
            }
            OutlinedTextField(value = email, onValueChange = { email = it }, label = { Text("ایمیل") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
            OutlinedTextField(value = password, onValueChange = { password = it }, label = { Text("رمز عبور (حداقل ۸ کاراکتر)") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
            Spacer(Modifier.height(12.dp))
            Button(
                onClick = {
                    busy = true; message = null
                    scope.launch {
                        try {
                            val payload = com.kharidino.app.api.AuthPayload(email = email.trim(), password = password, name = name.trim().ifBlank { null })
                            val response = if (registerMode) ApiClient.service.register(payload) else ApiClient.service.login(payload)
                            user = response.user
                            message = if (user != null) "ورود با موفقیت انجام شد." else "پاسخ حساب کاربری معتبر نیست."
                        } catch (e: Exception) {
                            message = if (e is retrofit2.HttpException && e.code() == 409) "این ایمیل قبلاً ثبت شده است."
                                else if (e is retrofit2.HttpException && e.code() == 401) "ایمیل یا رمز عبور نادرست است."
                                else "عملیات انجام نشد؛ اطلاعات و اتصال را بررسی کن."
                        } finally { busy = false }
                    }
                },
                modifier = Modifier.fillMaxWidth(), enabled = !busy && email.isNotBlank() && password.length >= 8
            ) { Text(if (busy) "لطفاً صبر کن..." else if (registerMode) "ثبت‌نام" else "ورود") }
            TextButton(onClick = { registerMode = !registerMode; message = null }) {
                Text(if (registerMode) "حساب دارم؛ ورود" else "حساب ندارم؛ ثبت‌نام")
            }
            message?.let { Text(it, color = Muted, fontSize = 12.sp) }
        } else {
            Surface(color = Color(0xFF102A56), shape = RoundedCornerShape(20.dp), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(18.dp)) {
                    Icon(Icons.Default.AccountCircle, null, tint = Color.White, modifier = Modifier.size(42.dp))
                    Text(user!!.name, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 18.sp)
                    Text(user!!.email, color = Color(0xFFDCEBFF), fontSize = 12.sp)
                    Text("سطح دسترسی: " + when (user!!.role) { "admin" -> "مدیر"; "seller", "merchant" -> "فروشنده"; else -> "کاربر" }, color = Color.White, fontSize = 12.sp)
                }
            }
            Spacer(Modifier.height(14.dp))
            if (user!!.role == "admin") AccountRow("پنل مدیریت", Icons.Default.AdminPanelSettings) { onOpen("admin") }
            if (user!!.role == "seller" || user!!.role == "merchant") AccountRow("پنل فروشندگی", Icons.Default.Store) { onOpen("seller/dashboard") }
            AccountRow("سفارش‌های من", Icons.Default.ReceiptLong) { onOpen("orders") }
            AccountRow("پشتیبانی و راهنما", Icons.Default.SupportAgent) { onOpen("support") }
            TextButton(onClick = {
                busy = true
                scope.launch {
                    try { ApiClient.service.logout(); user = null; password = ""; message = "از حساب خارج شدی." }
                    catch (_: Exception) { message = "خروج انجام نشد؛ دوباره تلاش کن." }
                    finally { busy = false }
                }
            }, enabled = !busy) { Text("خروج از حساب") }
            message?.let { Text(it, color = Muted, fontSize = 12.sp) }
        }
    }
}

@Composable
private fun AccountRow(label: String, icon: androidx.compose.ui.graphics.vector.ImageVector, onClick: () -> Unit) {
    Surface(color = Surface, shape = RoundedCornerShape(15.dp), modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp).clickable(onClick = onClick)) {
        Row(Modifier.padding(15.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(icon, null, tint = Brand)
            Spacer(Modifier.width(12.dp))
            Text(label, color = Ink, modifier = Modifier.weight(1f), fontWeight = FontWeight.Medium)
            Icon(Icons.Default.ChevronLeft, null, tint = Muted)
        }
    }
}

@Composable
private fun EmptyState(message: String, action: String, onClick: () -> Unit) {
    Column(Modifier.fillMaxWidth().padding(22.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(Icons.Default.CloudOff, null, tint = Muted, modifier = Modifier.size(34.dp))
        Spacer(Modifier.height(8.dp))
        Text(message, color = Muted, fontSize = 13.sp)
        TextButton(onClick = onClick) { Text(action) }
    }
}

@Composable
private fun ProductDialog(product: Product, onDismiss: () -> Unit, onAdd: () -> Unit) {
    AlertDialog(onDismissRequest = onDismiss,
        title = { Text(product.name, color = Ink, fontWeight = FontWeight.Bold) },
        text = {
            Column {
                Box(Modifier.fillMaxWidth().height(170.dp).clip(RoundedCornerShape(15.dp)).background(Color(0xFFF3F5F9)), contentAlignment = Alignment.Center) {
                    if (product.image.isNotBlank()) AsyncImage(model = if (product.image.startsWith("http")) product.image else KHARIDINO_BASE_URL.trimEnd('/') + product.image, contentDescription = product.name)
                    else Icon(Icons.Default.Inventory2, null, tint = Muted, modifier = Modifier.size(48.dp))
                }
                Spacer(Modifier.height(12.dp))
                Text(product.description.ifBlank { "برای دیدن جزئیات کامل و پیشنهاد فروشندگان، بخش محصول در فروشگاه را باز کن." }, color = Muted, fontSize = 13.sp)
                Spacer(Modifier.height(8.dp))
                Text(if (product.price > 0) "%,d تومان".format(product.price) else "برای مشاهده قیمت، جزئیات محصول را بررسی کن", color = Brand, fontWeight = FontWeight.Bold)
            }
        },
        confirmButton = { Button(onClick = onAdd) { Text("مشاهده و خرید") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("بستن") } })
}

class PortalActivity : ComponentActivity() {
    @Suppress("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val path = intent.getStringExtra("path") ?: "login"
        val webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.mixedContentMode = android.webkit.WebSettings.MIXED_CONTENT_NEVER_ALLOW
            webViewClient = WebViewClient()
            loadUrl(KHARIDINO_BASE_URL + path.trimStart('/'))
        }
        setContentView(webView)
    }
}
