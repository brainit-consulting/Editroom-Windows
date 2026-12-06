const $=id=>document.getElementById(id), words=$('words'), pick=$('pick');
let list=[], index=0, frame=0, size=38, checked=new Set();
try {checked=new Set(JSON.parse(localStorage.getItem('rc.takes')||'[]'))} catch {}
const text=i=>cues[i][1]||'In your own words, explain something you know well for twenty seconds. Then enter exactly what you said in ReelChisel.';
function stop(){
  cancelAnimationFrame(frame); frame=0; $('scroll').textContent='Auto-scroll';
}
function progress(){
  const n=list.filter(i=>checked.has(cues[i][0])).length;
  $('count').textContent=n+' of '+list.length+' recorded';
  const bar=document.querySelector('progress');bar.max=list.length;bar.value=n;
  list.forEach((i,j)=>pick.options[j].textContent=(checked.has(cues[i][0])?'✓ ':'')+(j+1)+'. '+cues[i][0]);
}
function show(j){
  stop();index=j;pick.selectedIndex=j;
  const i=list[j], title=cues[i][0];
  $('direction').textContent=(cues[i][1]?title:'Improvise · use this idea').toUpperCase();
  words.textContent=text(i);
  if(title.startsWith('Contrast')){
    const stress=title.split(' ').pop(), parts=text(i).split(stress);
    const bold=document.createElement('strong');bold.textContent=stress;bold.style.color='var(--accent)';
    words.replaceChildren(parts[0],bold,parts[1]);
  }
  words.scrollTop=0;$('done').checked=checked.has(title);
  $('prev').disabled=!j;$('next').disabled=j===list.length-1;progress();
}
function programme(){
  list=$('mode').value==='creator'?[0,1,2,3,10,11,12,13,14]:cues.map((_,i)=>i).slice(0,Number($('mode').value));
  pick.replaceChildren(...list.map(()=>new Option()));
  $('paper').textContent='ReelChisel · '+$('mode').selectedOptions[0].textContent+'\nRecord each cue separately in Narration → My Voice.\n\n'+list.map(i=>cues[i][0]+'\n'+text(i)).join('\n\n');
  show(0);
}
$('mode').onchange=programme;pick.onchange=()=>show(pick.selectedIndex);
$('prev').onclick=()=>show(index-1);$('next').onclick=()=>show(index+1);
$('done').onchange=e=>{
  checked[e.target.checked?'add':'delete'](cues[list[index]][0]);
  try{localStorage.setItem('rc.takes',JSON.stringify([...checked]))}catch{}
  progress();
};
$('theme').onclick=e=>e.target.textContent=document.documentElement.classList.toggle('light')?'Dark mode':'Light mode';
for(const [id,d] of [['minus',-4],['plus',4]])$(id).onclick=()=>{size=Math.max(22,Math.min(84,size+d));words.style.fontSize=size+'px'};
$('scroll').onclick=()=>{
  if(frame)return stop();
  if(words.scrollHeight<=words.clientHeight){$('scroll').textContent='Whole cue visible';return}
  if(words.scrollTop+words.clientHeight>=words.scrollHeight-1)words.scrollTop=0;
  let y=words.scrollTop,last=performance.now();
  $('scroll').textContent='Pause scrolling';
  function tick(t){
    y+=Math.max(0,t-last)*Number($('speed').value)/1000;last=t;words.scrollTop=y;
    if(y+words.clientHeight>=words.scrollHeight)return stop();
    frame=requestAnimationFrame(tick);
  }
  frame=requestAnimationFrame(tick);
};
$('print').onclick=()=>window.print();
$('save').onclick=()=>{
  const a=document.createElement('a');a.download='ReelChisel-reading-sheet.txt';
  a.href=URL.createObjectURL(new Blob([$('paper').textContent],{type:'text/plain'}));a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
};
programme();
