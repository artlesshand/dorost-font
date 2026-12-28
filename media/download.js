// Preserve ordinary links for local files, modifier clicks and browsers without streams.
if(location.protocol.startsWith('http') && window.ReadableStream && window.fetch){
 const transfers=document.createElement('div')
 transfers.className='transfers'
 document.body.append(transfers)
 for(const link of document.querySelectorAll('a[download]')){
  const feedback=document.createElement('span')
  feedback.className='transfer'
  feedback.setAttribute('role','status')
  transfers.append(feedback)
  let dismiss
  link.addEventListener('click',async event=>{
   if(event.metaKey||event.ctrlKey||event.altKey||event.shiftKey)return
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
    const file=new URL(link.href)
    const digest=link.dataset.sha256
    if(digest)file.searchParams.set('v',digest.slice(0,16))
    const response=await fetch(file,{signal:controller.signal,cache:'no-cache'})
    if(!response.ok)throw Error()
    const reader=response.body.getReader()
    const expected=Number(link.dataset.bytes)
    const total=expected || Number(response.headers.get('content-length'))
    const progress=document.createElement('progress')
    progress.setAttribute('aria-label','پیشرفت دریافت فایل')
    if(total>0){
     progress.max=total
     feedback.append(progress)
    }
    const chunks=[]
    let length=0
    while(true){
     const {value,done}=await reader.read()
     if(done)break
     watchdog()
     length+=value.length
     if(expected && length>expected){controller.abort();throw invalid}
     chunks.push(value)
     progress.value=length
    }
    clearTimeout(timeout)
    if(!length || (expected && length!==expected))throw invalid
    const blob=new Blob(chunks,{type:response.headers.get('content-type')||'application/octet-stream'})
    chunks.length=0
    if(digest && window.crypto?.subtle){
     const hash=await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())
     if(Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')!==digest)throw invalid
    }
    const save=document.createElement('a')
    save.href=URL.createObjectURL(blob)
    save.download=link.href.split('/').pop()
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
    if(link.dataset.sha256)direct.href=link.href+'?v='+link.dataset.sha256.slice(0,16)
    direct.removeAttribute('aria-busy')
    direct.className=''
    direct.textContent='دریافت مستقیم'
    const close=document.createElement('button')
    close.textContent='بستن'
    close.onclick=()=>{feedback.replaceChildren();link.focus()}
    if(damaged){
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
