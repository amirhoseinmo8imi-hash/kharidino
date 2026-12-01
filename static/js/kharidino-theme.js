/* Kharidino theme compatibility layer.
   The global display-preferences controller owns theme changes when its panel exists. */
(function(){
  'use strict';
  var root=document.body;
  if(!root)return;
  var KEY='kharidino-display-preferences';
  function preferred(){return window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}
  function savedTheme(){
    try{
      var value=JSON.parse(localStorage.getItem(KEY)||'{}');
      return value&&['light','dark'].indexOf(value.theme)>=0?value.theme:preferred();
    }catch(e){return preferred();}
  }
  function apply(mode){
    var dark=mode==='dark';
    root.classList.toggle('kh-modern-dark',dark);
    root.setAttribute('data-theme',dark?'dark':'light');
    var b=document.querySelector('[data-theme-toggle]');
    if(b){b.setAttribute('aria-pressed',dark?'true':'false');b.setAttribute('aria-label',dark?'فعال‌کردن حالت روشن':'فعال‌کردن حالت تاریک');b.title=dark?'حالت روشن':'حالت تاریک';}
  }
  apply(savedTheme());
  /* Avoid a second click handler: display-preferences.js is the single source of truth. */
  if(document.getElementById('kh-preferences-panel'))return;
  document.addEventListener('click',function(e){
    var b=e.target.closest&&e.target.closest('[data-theme-toggle]');
    if(!b)return;
    apply(root.classList.contains('kh-modern-dark')?'light':'dark');
  });
})();
