// Keep the playhead when changing warning styles on either edition.
function createFilmPlayer(base){
const $=s=>document.querySelector(s)
const film=$('video'),seek=$('.bar input'),bar=$('.bar')
film.controls=false
bar.hidden=false
const filmLoading=$('#film-loading')
const watchButton=$('#watch')
const initialLabel=watchButton.getAttribute('aria-label')
function updateFilm(){
 filmLoading.hidden=!!film.error || film.hidden || !(film.readyState<1 || film.seeking || (!film.paused && film.readyState<3))
 watchButton.hidden=!filmLoading.hidden || film.hidden || !film.paused || film.controls || (film.currentTime>0 && !film.ended)
 watchButton.setAttribute('aria-label',film.ended?'إعادة التشغيل':initialLabel)
 film.setAttribute('aria-busy',String(!filmLoading.hidden))
}
for(const event of ['loadstart','loadedmetadata','loadeddata','waiting','stalled','seeking','seeked','play','playing','pause','canplay','ended']){
 film.addEventListener(event,updateFilm)
}
updateFilm()
$('#film-error button').onclick=()=>{
 $('#film-error').hidden=$('#film-text').hidden=true
 film.hidden=bar.hidden=false
 film.style.display=''
 film.load()
 updateFilm()
}
function filmError(){
 watchButton.hidden=true
 filmLoading.hidden=true
 film.setAttribute('aria-busy','false')
 bar.hidden=true
 film.hidden=true
 film.style.display='none'
 $('#film-error').hidden=false
 $('#film-text').hidden=false
}
film.addEventListener('error',filmError)
if(film.error)filmError()
function playPause(){if(film.paused) film.play().catch(()=>{film.controls=true;bar.style.display='none';updateFilm()});else film.pause()}
film.onclick=$('#toggle').onclick=playPause
watchButton.onclick=()=>{ $('#toggle').focus({preventScroll:true});playPause() }
film.onplay=film.onpause=film.onended=film.onseeked=()=>{
 $('#toggle path').setAttribute('d',film.paused?'M6 4v16l13-8Z':'M5 4h4v16H5zM15 4h4v16h-4z')
 $('#toggle').setAttribute('aria-label',film.ended?'إعادة التشغيل':film.paused?'تشغيل':'إيقاف مؤقت')
}
const clock=t=>'0:'+String(Math.floor(t)).padStart(2,'0')
film.onloadedmetadata=film.ontimeupdate=()=>{
 if(!Number.isFinite(film.duration))return
 seek.max=film.duration
 seek.value=film.currentTime
 $('.bar time').textContent=clock(film.currentTime)+' / '+clock(film.duration)
}
seek.oninput=()=>film.currentTime=Number(seek.value)
$('#full').onclick=()=>{
 if(document.fullscreenElement) document.exitFullscreen()
 else if(document.fullscreenEnabled) $('.film').requestFullscreen()
 else film.webkitEnterFullscreen?.()
}
if(!document.fullscreenEnabled&&!film.webkitEnterFullscreen) $('#full').remove()
return function switchFilm(highlight){
 const src=base+(highlight?'-highlight':'')+'.mp4'
 if(film.getAttribute('src')===src)return
 const resume=!film.paused
 const position=film.ended?0:film.currentTime
 film.pause()
 film.hidden=false
 film.style.display=''
 bar.hidden=false
 $('#film-error').hidden=true
 $('#film-text').hidden=true
 $('#film-error a').href=src
 film.addEventListener('loadedmetadata',()=>{
  if(film.getAttribute('src')!==src)return
  if(position)film.currentTime=position
  if(resume)film.play().catch(()=>{})
 },{once:true})
 film.src=src
 film.load()
 updateFilm()
}
}
