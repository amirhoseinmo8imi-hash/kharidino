package com.kharidino.app.api

import com.kharidino.app.BuildConfig
import retrofit2.http.GET
import retrofit2.http.Query
import retrofit2.http.Path
import retrofit2.http.Body
import retrofit2.http.POST
import retrofit2.http.PUT
import retrofit2.http.DELETE

val KHARIDINO_BASE_URL: String = BuildConfig.KHARIDINO_BASE_URL

data class Product(
    val id: Int,
    val name: String,
    val description: String = "",
    val price: Long = 0,
    val image: String = "",
    val category_id: Int? = null,
    val category: String = "",
    val offers: List<Offer> = emptyList()
)

data class Offer(
    val id: Int,
    val store_id: Int,
    val store: String,
    val price: Long,
    val url: String = "",
    val in_stock: Boolean = true
)

data class ProductResponse(
    val items: List<Product>,
    val total: Int,
    val offset: Int,
    val limit: Int
)

data class Category(
    val id: Int,
    val name: String,
    val icon: String = "",
    val description: String = ""
)

data class CategoryResponse(val items: List<Category>)

data class SearchResponse(val items: List<Product>, val total: Int)

data class CompareProduct(
    val id: Int,
    val name: String,
    val description: String = "",
    val price: Long = 0,
    val image: String = "",
    val category_id: Int? = null,
    val category: String = "",
    val base_price: Long = 0,
    val lowest_offer_price: Long? = null,
    val highest_offer_price: Long? = null,
    val offer_count: Int = 0,
    val offers: List<Offer> = emptyList()
)

data class CompareResponse(
    val items: List<CompareProduct>,
    val count: Int
)


data class MobileUser(val id: Int, val name: String, val email: String, val role: String)
data class SessionResponse(val authenticated: Boolean, val user: MobileUser? = null)
data class AuthPayload(val email: String, val password: String, val name: String? = null)
data class CartItem(val product: Product, val quantity: Int, val unit_price: Long, val subtotal: Long)
data class CartResponse(val items: List<CartItem>, val count: Int, val total: Long, val currency: String = "IRR")
data class QuantityPayload(val quantity: Int)
data class ApiMessage(val ok: Boolean = false, val authenticated: Boolean = false, val message: String? = null, val user: MobileUser? = null)
data class CapabilitiesResponse(val authenticated: Boolean, val role: String? = null, val capabilities: List<String> = emptyList())

interface KharidinoApi {

    @GET("api/mobile/session")
    suspend fun session(): SessionResponse

    @POST("api/mobile/auth/login")
    suspend fun login(@Body payload: AuthPayload): SessionResponse

    @POST("api/mobile/auth/register")
    suspend fun register(@Body payload: AuthPayload): SessionResponse

    @POST("api/mobile/auth/logout")
    suspend fun logout(): ApiMessage

    @GET("api/mobile/cart")
    suspend fun cart(): CartResponse

    @POST("api/mobile/cart/items/{id}")
    suspend fun addCartItem(@Path("id") id: Int, @Body payload: QuantityPayload = QuantityPayload(1)): CartResponse

    @PUT("api/mobile/cart/items/{id}")
    suspend fun updateCartItem(@Path("id") id: Int, @Body payload: QuantityPayload): CartResponse

    @DELETE("api/mobile/cart/items/{id}")
    suspend fun removeCartItem(@Path("id") id: Int): CartResponse

    @GET("api/mobile/account/capabilities")
    suspend fun capabilities(): CapabilitiesResponse

    @GET("api/mobile/barcode/{code}")
    suspend fun barcodeLookup(@Path("code") code: String): Map<String, Any?>

    @GET("api/mobile/health")
    suspend fun health(): Map<String, Any>

    @GET("api/mobile/categories")
    suspend fun categories(): CategoryResponse

    @GET("api/mobile/products")
    suspend fun products(
        @Query("category_id") categoryId: Int? = null,
        @Query("q") query: String? = null,
        @Query("limit") limit: Int = 50,
        @Query("offset") offset: Int = 0
    ): ProductResponse

    @GET("api/mobile/products/{id}")
    suspend fun product(@Path("id") id: Int): Product

    @GET("api/mobile/search")
    suspend fun search(@Query("q") query: String): SearchResponse

    @GET("api/mobile/compare")
    suspend fun compare(@Query("ids") productIds: String): CompareResponse
}
