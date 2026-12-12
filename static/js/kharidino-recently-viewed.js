/* Kharidino recently viewed: local-device history, hydrated from the active catalog. */
(function(){
  'use strict';
  const KEY='kharidino.recentlyViewed.v1';
  const LIMIT=8;
  function read(){
    try{const value=JSON.parse(localStorage.getItem(KEY)||'[]');return Array.isArray(value)?value.map(Number).filter(n=>Number.isSafeInteger(n)&&n>0).slice(0,LIMIT):[];}catch(_){return [];}
  }
  function remember(){
    const match=window.location.pathname.match(/^\/product\/(\d+)\/?$/);
    if(!match)return;
    const id=Number(match[1]);
    if(!Number.isSafeInteger(id)||id<1)return;
    const ids=[id,...read().filter(item=>item!==id)].slice(0,LIMIT);
    try{localStorage.setItem(KEY,JSON.stringify(ids));}catch(_){}
  }
  function node(tag,className,text){
    const el=document.createElement(tag);
    if(className)el.className=className;
    if(text!==undefined)el.textContent=text;
    return el;
  }
  async function render(){
    const home=document.querySelector('.kdg-home');
    const target=document.querySelector('.kdg-home #categories');
    if(!home||!target)return;
    const ids=read();
    if(!ids.length)return;
    try{
      const response=await fetch('/api/catalog/recently-viewed?ids='+encodeURIComponent(ids.join(',')),{headers:{Accept:'application/json'},cache:'no-store'});
      if(!response.ok)return;
      const data=await response.json();
      const items=Array.isArray(data.items)?data.items:[];
      if(!items.length)return;
      const section=node('section','kh-recently-viewed');
      section.setAttribute('aria-label','محصولاتی که اخیراً دیده‌ای');
      const heading=node('div','kh-recent-head');
      const copy=node('div','');
      copy.append(node('span','', 'بازگشت به انتخاب‌ها'));
      copy.append(node('h2','', 'بازدیدهای اخیر'));
      heading.append(copy);
      const clear=node('button','kh-recent-clear','پاک کردن تاریخچه');
      clear.type='button';
      clear.addEventListener('click',function(){
        try{localStorage.removeItem(KEY);}catch(_){}
        section.remove();
      });
      heading.append(clear);
      section.append(heading);
      const grid=node('div','kh-recent-grid');
      items.forEach(function(item){
        const link=node('a','kh-recent-card');
        link.href=item.url;
        if(item.image){
          const img=node('img');
          img.src=item.image;
          img.alt=item.name||'محصول خریدینو';
          img.loading='lazy';
          link.append(img);
        }else{
          link.append(node('span','kh-recent-placeholder','▦'));
        }
        const body=node('span','kh-recent-info');
        body.append(node('strong','',item.name||'محصول'));
        if(item.category)body.append(node('small','',item.category));
        if(Number(item.price)>0)body.append(node('b','',new Intl.NumberFormat('fa-IR').format(Number(item.price))+' تومان'));
        link.append(body);
        grid.append(link);
      });
      section.append(grid);
      target.parentNode.insertBefore(section,target);
    }catch(_){}
  }
  remember();
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',render);else render();
})();