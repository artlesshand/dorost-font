// Preserve ordinary links for local files, modifier clicks and browsers without streams.
if(location.protocol.startsWith('http') && window.ReadableStream && window.fetch){
 const transfers=document.createElement('div')
 transfers.className='transfers'
 document.body.append(transfers)
 for(const link of document.querySelectorAll('a[download],button[data-url]')){
  const feedback=document.createElement('span')
  feedback.className='transfer'
  feedback.setAttribute('role','status')
  transfers.append(feedback)
  let dismiss
  link.addEventListener('click',async event=>{
   if(!link.dataset.parts && (event.metaKey||event.ctrlKey||event.altKey||event.shiftKey))return
   event.preventDefault()
   if(link.getAttribute('aria-busy')==='true')return
   link.setAttribute('aria-busy','true')
   clearTimeout(dismiss)
   feedback.classList.add('busy')
   feedback.textContent=link.closest('#spelling')?'در حال دریافت «درست · املا»…':'در حال دریافت…'
   const controller=new AbortController()
   const invalid=new Error('Download verification failed')
   let timeout
   function watchdog(){
    clearTimeout(timeout)
    timeout=setTimeout(()=>controller.abort(),45000)
   }
   try{
    watchdog()
    const file=new URL(link.dataset.url || link.href,document.baseURI)
    const digest=link.dataset.sha256
    if(digest)file.searchParams.set('v',digest.slice(0,16))
    const count=Number(link.dataset.parts||1)
    const expected=Number(link.dataset.bytes)
    const chunks=[]
    let length=0
    let mime
    const progress=document.createElement('progress')
    for(let i=1;i<=count;i++){
    const url=new URL(file)
    if(count>1)url.pathname+='.'+i
    const response=await fetch(url,{signal:controller.signal,cache:'no-cache'})
    mime=count>1?'application/zip':response.headers.get('content-type')
    if(!response.ok)throw Error()
    const reader=response.body.getReader()
    const total=expected || Number(response.headers.get('content-length'))
    progress.setAttribute('aria-label','پیشرفت دریافت فایل')
    if(total>0){
     progress.max=total
     feedback.append(progress)
    }
    while(true){
     const {value,done}=await reader.read()
     if(done)break
     watchdog()
     length+=value.length
     if(expected && length>expected){controller.abort();throw invalid}
     chunks.push(value)
     progress.value=length
    }
    }
    clearTimeout(timeout)
    if(!length || (expected && length!==expected))throw invalid
    const blob=new Blob(chunks,{type:mime||'application/octet-stream'})
    chunks.length=0
    if(digest && window.crypto?.subtle){
     const hash=await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())
     if(Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')!==digest)throw invalid
    }
    const save=document.createElement('a')
    save.href=URL.createObjectURL(blob)
    save.download=file.pathname.split('/').pop()
    document.body.append(save)
    save.click()
    save.remove()
    setTimeout(()=>URL.revokeObjectURL(save.href),60000)
    feedback.textContent='فایل دریافت شد.'
    dismiss=setTimeout(()=>feedback.replaceChildren(),3000)
   }catch(reason){
    const damaged=reason===invalid
    feedback.textContent=damaged?'فایل با نسخهٔ اصلی یکسان نیست. ':'دریافت ناموفق بود. '
    const direct=link.cloneNode(false)
    if(!link.dataset.parts && link.dataset.sha256)direct.href=link.href+'?v='+link.dataset.sha256.slice(0,16)
    direct.removeAttribute('aria-busy')
    direct.className=''
    direct.textContent='دریافت مستقیم'
    const close=document.createElement('button')
    close.textContent='بستن'
    close.onclick=()=>{feedback.replaceChildren();link.focus()}
    if(damaged || link.dataset.parts){
     const retry=document.createElement('button')
     retry.textContent='تلاش دوباره'
     retry.onclick=()=>link.click()
     feedback.append(retry,close)
    }else feedback.append(direct,close)
   }finally{
    clearTimeout(timeout)
    feedback.classList.remove('busy')
    link.removeAttribute('aria-busy')
   }
  })
 }
}
