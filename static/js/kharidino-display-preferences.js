/* Kharidino appearance and accessibility preferences. All preferences stay on this device. */
(function(){
  'use strict';
  var KEY='kharidino-display-preferences';
  var root=document.documentElement;
  var body=document.body;
  if(!body)return;
  var defaults={theme:'system',font:'system',size:100,compact:false,reducedMotion:false};
  var prefs=Object.assign({},defaults);
  try{prefs=Object.assign(prefs,JSON.parse(localStorage.getItem(KEY)||'{}'));}catch(e){}
  if(['light','dark','system'].indexOf(prefs.theme)<0)prefs.theme='system';
  if(['system','tahoma','arial'].indexOf(prefs.font)<0)prefs.font='system';
  prefs.size=Math.max(90,Math.min(120,Number(prefs.size)||100));
  var media=window.matchMedia?window.matchMedia('(prefers-color-scheme: dark)'):null;
  function resolvedTheme(){return prefs.theme==='system'?(media&&media.matches?'dark':'light'):prefs.theme;}
  function save(){try{localStorage.setItem(KEY,JSON.stringify(prefs));}catch(e){}}
  function apply(){
    var theme=resolvedTheme(),dark=theme==='dark';
    body.classList.toggle('kh-modern-dark',dark);
    body.classList.toggle('kh-pref-compact',!!prefs.compact);
    body.classList.toggle('kh-pref-reduced-motion',!!prefs.reducedMotion);
    body.setAttribute('data-theme',theme);
    root.style.setProperty('--kh-user-font-scale',(Number(prefs.size)||100)/100);
    root.setAttribute('data-kh-font',prefs.font||'system');
    var toggle=document.querySelector('[data-theme-toggle]');
    if(toggle){toggle.setAttribute('aria-pressed',dark?'true':'false');toggle.setAttribute('aria-label',dark?'فعال‌کردن حالت روشن':'فعال‌کردن حالت تاریک');toggle.title=dark?'حالت روشن':'حالت تاریک';}
    document.querySelectorAll('[data-pref-theme]').forEach(function(b){b.classList.toggle('is-active',b.getAttribute('data-pref-theme')===prefs.theme);});
    var font=document.querySelector('[data-pref-font]');if(font)font.value=prefs.font;
    var size=document.querySelector('[data-pref-size]'),out=document.querySelector('[data-pref-size-label]');
    if(size)size.value=prefs.size;if(out)out.textContent=String(prefs.size).replace(/[0-9]/g,function(d){return '۰۱۲۳۴۵۶۷۸۹'[Number(d)]})+'٪';
    var compact=document.querySelector('[data-pref-compact]');if(compact)compact.checked=!!prefs.compact;
    var motion=document.querySelector('[data-pref-motion]');if(motion)motion.checked=!!prefs.reducedMotion;
  }
  function openPanel(){var p=document.getElementById('kh-preferences-panel');if(!p)return;p.hidden=false;document.body.classList.add('kh-preferences-open');var close=p.querySelector('[data-preferences-close]:not(.kh-preferences-backdrop)');if(close)close.focus();}
  function closePanel(){var p=document.getElementById('kh-preferences-panel');if(!p)return;p.hidden=true;document.body.classList.remove('kh-preferences-open');var trigger=document.querySelector('[data-preferences-open]');if(trigger)trigger.focus();}
  document.addEventListener('click',function(e){
    var t=e.target.closest&&e.target.closest('[data-theme-toggle]');
    if(t){prefs.theme=resolvedTheme()==='dark'?'light':'dark';save();apply();return;}
    if(e.target.closest&&e.target.closest('[data-preferences-open]')){openPanel();return;}
    if(e.target.closest&&e.target.closest('[data-preferences-close]')){closePanel();return;}
    var theme=e.target.closest&&e.target.closest('[data-pref-theme]');
    if(theme){prefs.theme=theme.getAttribute('data-pref-theme');save();apply();return;}
    if(e.target.closest&&e.target.closest('[data-pref-reset]')){prefs=Object.assign({},defaults);save();apply();return;}
  });
  document.addEventListener('change',function(e){
    var t=e.target;
    if(t.matches('[data-pref-font]'))prefs.font=t.value;
    else if(t.matches('[data-pref-size]'))prefs.size=Math.max(90,Math.min(120,Number(t.value)||100));
    else if(t.matches('[data-pref-compact]'))prefs.compact=t.checked;
    else if(t.matches('[data-pref-motion]'))prefs.reducedMotion=t.checked;
    else return;
    save();apply();
  });
  document.addEventListener('keydown',function(e){if(e.key==='Escape'){var p=document.getElementById('kh-preferences-panel');if(p&&!p.hidden)closePanel();}});
  if(media){var listener=function(){if(prefs.theme==='system')apply();};if(media.addEventListener)media.addEventListener('change',listener);else if(media.addListener)media.addListener(listener);}
  apply();
})();
