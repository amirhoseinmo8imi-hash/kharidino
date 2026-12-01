(function(){
'use strict';
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>Array.from(r.querySelectorAll(s));
const badge=$('[data-notification-unread]'), pageCount=$('[data-notification-page-count]');
const token=($('meta[name="csrf-token"]')||{}).content||'';
function updateCount(count){count=Math.max(0,Number(count)||0);if(badge){badge.textContent=count>99?'99+':String(count);badge.hidden=count===0;}if(pageCount)pageCount.textContent=String(count);}
async function refresh(){if(!badge)return;try{const r=await fetch('/api/notifications?limit=1',{headers:{Accept:'application/json'},cache:'no-store',credentials:'same-origin'});if(r.ok){const d=await r.json();updateCount(d.unread_count);}}catch(e){}}
async function post(url,body){const headers={'Accept':'application/json','X-CSRF-Token':token};if(body)headers['Content-Type']='application/json';const r=await fetch(url,{method:'POST',headers,body:body?JSON.stringify(body):undefined,credentials:'same-origin'});if(!r.ok)throw new Error('request failed');return r.json();}
document.addEventListener('click',async e=>{
 const read=e.target.closest('[data-notification-read]'), all=e.target.closest('[data-notification-read-all]');
 if(read){try{await post('/api/notifications/'+read.getAttribute('data-notification-read')+'/read');const item=read.closest('.kh-notification-item');if(item){item.classList.remove('is-unread');read.remove();}await refresh();}catch(err){}}
 if(all){try{await post('/api/notifications/read-all');$$('.kh-notification-item').forEach(item=>{item.classList.remove('is-unread');const b=$('[data-notification-read]',item);if(b)b.remove();});updateCount(0);}catch(err){}}
});
const save=$('[data-notification-save]');
if(save)save.addEventListener('click',async()=>{
 const status=$('[data-notification-save-status]'),data={};
 $$('[data-notification-pref]').forEach(el=>{const key=el.getAttribute('data-notification-pref');data[key]=el.type==='checkbox'?el.checked:el.value;});
 save.disabled=true;if(status)status.textContent='در حال ذخیره…';
 try{await post('/api/notification-preferences',data);if(status)status.textContent='تنظیمات ذخیره شد.';}
 catch(e){if(status)status.textContent='ذخیره تنظیمات انجام نشد. دوباره تلاش کن.';}
 finally{save.disabled=false;}
});
refresh();if(badge)window.setInterval(refresh,30000);
})();