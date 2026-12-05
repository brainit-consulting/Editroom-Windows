const el=s=>document.querySelector(s),v=el('video'),p=el('button'),r=el('input'),look=el('select')
function seek(){v.currentTime=Number(r.value)}
function sync(){
 r.value=v.currentTime
 el('output').textContent='00:'+String(Math.floor(v.currentTime)).padStart(2,'0')
 p.textContent=v.paused?'▶':'Ⅱ'
 p.setAttribute('aria-label',v.paused?'Play sample':'Pause sample')
}
r.oninput=seek
p.onclick=async()=>{
 if(!v.paused)return v.pause()
 if(v.readyState===0)seek()
 try{await v.play()}catch{el('figcaption span').textContent='Cannot play this sample'}
}
for(const event of ['play','pause','timeupdate','ended'])v.addEventListener(event,sync)
look.onchange=()=>v.style.filter=['none','sepia(.48) saturate(1.55) brightness(1.18)','sepia(.4) hue-rotate(165deg) brightness(.85)','grayscale(1) contrast(1.26)'][look.selectedIndex]

