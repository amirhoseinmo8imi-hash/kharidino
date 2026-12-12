/* Progressive voice search for the Kharidino storefront. */
(function(){
  'use strict';
  document.addEventListener('click',function(event){
    const button=event.target.closest('[data-voice-search]');
    if(!button)return;
    const Speech=window.SpeechRecognition||window.webkitSpeechRecognition;
    const form=button.closest('form');
    const input=form&&form.querySelector('input[name="q"]');
    if(!Speech||!input){button.title='جستجوی صوتی در این مرورگر پشتیبانی نمی‌شود';return;}
    const recognition=new Speech();
    recognition.lang=document.documentElement.lang==='en'?'en-US':'fa-IR';
    recognition.interimResults=false;
    recognition.maxAlternatives=1;
    button.disabled=true;
    button.classList.add('is-listening');
    recognition.onresult=function(e){const phrase=e.results&&e.results[0]&&e.results[0][0]?e.results[0][0].transcript:'';if(phrase){input.value=phrase;form.requestSubmit();}};
    recognition.onerror=function(){button.title='صدای شما دریافت نشد؛ دوباره تلاش کنید';};
    recognition.onend=function(){button.disabled=false;button.classList.remove('is-listening');};
    try{recognition.start();}catch(e){button.disabled=false;button.classList.remove('is-listening');}
  });
})();