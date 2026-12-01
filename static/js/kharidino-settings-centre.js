/* Kharidino settings centre: appearance, language shell, storage diagnostics and chat preferences. */
(function(){
'use strict';
const PREF='kharidino-display-preferences', CHAT='kharidino-chat-preferences', root=document.documentElement;
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
const read=(k,d)=>{try{return Object.assign({},d,JSON.parse(localStorage.getItem(k)||'{}'))}catch(e){return Object.assign({},d)}};
const chat=read(CHAT,{enterToSend:true,notifications:true,sound:false,compact:false});
function saveChat(){try{localStorage.setItem(CHAT,JSON.stringify(chat))}catch(e){}}
const dict={
fa:{home:'خانه',categories:'دسته‌بندی',search:'جستجو',cart:'سبد خرید',account:'حساب',settings:'تنظیمات',explore:'اکسپلور',compare:'مقایسه',cinema:'سینما',close:'بستن',appearance:'ظاهر برنامه',language:'زبان برنامه',storage:'فضای ذخیره‌سازی',chat:'تنظیمات چت',light:'روشن',dark:'تاریک',system:'مطابق دستگاه',reset:'بازنشانی تنظیمات',font:'نوع فونت',size:'اندازه نوشته',compact:'نمای فشرده',motion:'کاهش انیمیشن',enter:'ارسال پیام با کلید Enter',notify:'اعلان پیام‌های جدید',sound:'صدای دریافت پیام',chatCompact:'حباب‌های جمع‌وجور چت',used:'فضای استفاده‌شده',clear:'پاک‌سازی حافظه موقت',storageNote:'پاک‌سازی فقط فایل‌های موقت کش خریدینو را حذف می‌کند؛ حساب، سفارش‌ها و پیام‌ها دست‌نخورده می‌مانند.'},
en:{home:'Home',categories:'Categories',search:'Search',cart:'Cart',account:'Account',settings:'Settings',explore:'Explore',compare:'Compare',cinema:'Cinema',close:'Close',appearance:'Appearance',language:'App language',storage:'Storage',chat:'Chat preferences',light:'Light',dark:'Dark',system:'System',reset:'Reset settings',font:'Font',size:'Text size',compact:'Compact layout',motion:'Reduce motion',enter:'Send with Enter',notify:'New message notifications',sound:'Message sound',chatCompact:'Compact chat bubbles',used:'Storage used',clear:'Clear temporary cache',storageNote:'This removes Kharidino temporary cache files only. Accounts, orders and messages are kept.'}
};
let lang=localStorage.getItem('kharidino-language')||'fa'; if(!['fa','en'].includes(lang))lang='fa';
function setText(el,t){if(el)el.textContent=t}
function applyLanguage(){
 const d=dict[lang];root.lang=lang;root.dir=lang==='fa'?'rtl':'ltr';document.body.classList.toggle('kh-language-en',lang==='en');
 const mobile=$$('.kh-app-bottom-nav .mobile-nav-item span');const vals=lang==='fa'?[d.home,d.categories,d.search,d.cart,d.account]:[d.home,d.categories,d.search,d.cart,d.account];mobile.forEach((e,i)=>setText(e,vals[i]));
 const nav=$$('.km-nav-primary .km-nav-link span');const map=lang==='fa'?['پیشنهادهای ویژه','همه خدمات','همه کالاها','فروشگاه‌ها','بازار خودرو','اکسپلور','سینما','مقایسه قیمت','راهنمای خرید','پشتیبانی']:['Featured','All services','All products','Stores','Vehicles','Explore','Cinema','Price comparison','Help','Support'];nav.forEach((e,i)=>{if(map[i])setText(e,map[i])});
 const head=$('#kh-preferences-title');setText(head,d.settings);
 const desc=$('.kh-preferences-head p');setText(desc,lang==='fa'?'ظاهر، زبان و تجربه خریدینو را مدیریت کن.':'Manage Kharidino appearance, language and experience.');
 $$('[data-i18n]').forEach(e=>{const k=e.getAttribute('data-i18n');if(d[k])setText(e,d[k])});
 const close=$('[data-preferences-close]:not(.kh-preferences-backdrop)');if(close)close.setAttribute('aria-label',d.close);
}
function applyChat(){
 document.body.classList.toggle('kh-chat-compact',!!chat.compact);
 const form=$('#vehicleChatCompose'),ta=form&&$('textarea[name="body"]',form);
 if(ta&&!ta.dataset.khEnterBound){ta.dataset.khEnterBound='1';ta.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&chat.enterToSend){e.preventDefault();if(form.requestSubmit)form.requestSubmit();else form.submit()}})}
}
function storageInfo(){
 const out=$('[data-storage-value]'),bar=$('[data-storage-bar]'),clear=$('[data-storage-clear]');
 if(!out)return;
 if(navigator.storage&&navigator.storage.estimate){navigator.storage.estimate().then(v=>{const used=v.usage||0,quota=v.quota||0;out.textContent=(used/1048576).toFixed(1)+' MB / '+(quota/1048576).toFixed(0)+' MB';if(bar)bar.value=quota?Math.min(100,used/quota*100):0}).catch(()=>{out.textContent='نامشخص'})}
 else out.textContent='در این مرورگر پشتیبانی نمی‌شود';
 if(clear&&!clear.dataset.bound){clear.dataset.bound='1';clear.addEventListener('click',async()=>{if(!confirm(lang==='fa'?'حافظه موقت خریدینو پاک شود؟':'Clear Kharidino temporary cache?'))return;clear.disabled=true;try{const keys=await caches.keys();await Promise.all(keys.filter(k=>k.toLowerCase().includes('kharidino')).map(k=>caches.delete(k)));out.textContent=lang==='fa'?'حافظه موقت پاک شد':'Temporary cache cleared';storageInfo()}catch(e){out.textContent=lang==='fa'?'پاک‌سازی در دسترس نیست':'Cleanup unavailable'}finally{clear.disabled=false}})}
}
function syncControls(){
 const langSel=$('[data-pref-language]');if(langSel)langSel.value=lang;
 const c=$('[data-chat-enter]');if(c)c.checked=!!chat.enterToSend;
 const n=$('[data-chat-notify]');if(n)n.checked=!!chat.notifications;
 const s=$('[data-chat-sound]');if(s)s.checked=!!chat.sound;
 const compact=$('[data-chat-compact]');if(compact)compact.checked=!!chat.compact;
}
document.addEventListener('change',e=>{
 const t=e.target;
 if(t.matches('[data-pref-language]')){lang=t.value==='en'?'en':'fa';try{localStorage.setItem('kharidino-language',lang)}catch(x){}applyLanguage();return}
 const key=t.matches('[data-chat-enter]')?'enterToSend':t.matches('[data-chat-notify]')?'notifications':t.matches('[data-chat-sound]')?'sound':t.matches('[data-chat-compact]')?'compact':null;
 if(key){chat[key]=t.checked;saveChat();applyChat();if(key==='notifications'&&t.checked&&'Notification'in window&&Notification.permission==='default')Notification.requestPermission().catch(()=>{});}
});
document.addEventListener('click',e=>{
 const search=e.target.closest&&e.target.closest('[data-focus-search]');if(search){const input=$('.km-search input[name="q"]');if(input){input.focus();input.scrollIntoView({behavior:'smooth',block:'center'})}}
});
document.addEventListener('kh-chat-incoming',()=>{if(!chat.sound)return;try{const C=window.AudioContext||window.webkitAudioContext;if(!C)return;const c=new C(),o=c.createOscillator(),g=c.createGain();o.connect(g);g.connect(c.destination);o.frequency.value=740;g.gain.value=.035;o.start();o.stop(c.currentTime+.09);o.onended=()=>c.close()}catch(e){}});
document.addEventListener('DOMContentLoaded',()=>{applyLanguage();applyChat();syncControls();storageInfo();});
window.KharidinoSettings={getChatPreferences:()=>Object.assign({},chat),getLanguage:()=>lang,refreshStorage:storageInfo};
})();
