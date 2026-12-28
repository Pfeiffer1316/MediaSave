// MediaSaveIG78 · 7.8. Runs in Scriptable, not a share extension.
// Only the requested post may be read. Never read password fields, cookies or browser storage.
async function notice(title,message,ok="확인",cancel=false) {
  const a=new Alert()
  a.title=title; a.message=message; a.addAction(ok)
  if(cancel) a.addCancelAction("취소")
  return (await a.presentAlert())===0
}
function trusted(link) {
  return typeof link==="string" && /^https:\/\/(?:[a-z0-9-]+\.)+(?:cdninstagram\.com|fbcdn\.net|instagram\.com)\//i.test(link)
}
function selectMedia(code,kind,allowRequest) {
  // Only inspect metadata belonging to this post on the official origin.
  const path=location.pathname.split('/').filter(Boolean)
  if(location.origin!=='https://www.instagram.com' || path[path.length-1]!==code ||
     !['reel','reels','p','tv'].includes(path[path.length-2])) return {error:'page'}
  if(document.querySelector('input[type="password"]'))return {error:'page'}
  const best=xs=>(xs||[]).filter(x=>x&&x.url).sort((a,b)=>(b.width||0)*(b.height||0)-(a.width||0)*(a.height||0))[0]?.url
  const collect=p=>{
    if(!p || ![p.code,p.shortcode].includes(code)) return []
    const rows=p.carousel_media || p.edge_sidecar_to_children?.edges?.map(e=>e.node) || [p]
    const data=[]
    for(const item of rows.slice(0,20)) {
      if(!item) continue
      const movie=best(item.video_versions)||item.video_url||item.video?.browser_native_hd_url||item.video?.browser_native_sd_url
      const image=best(item.image_versions2?.candidates)||item.display_url
      if(movie) data.push({type:'video',link:movie})
      else if(image && kind==='p' && !item.is_video && Number(item.media_type)!==2 && item.product_type!=='clips') data.push({type:'image',link:image})
    }
    return data
  }
  for(const el of document.querySelectorAll('script[type="application/json"],script[type="application/ld+json"]')) {
    if(!el.textContent.includes(code)) continue
    try {
      const todo=[JSON.parse(el.textContent)]
      while(todo.length) {
        const node=todo.pop()
        if(!node || typeof node!=='object') continue
        if(node['@type']==='VideoObject' && typeof node.contentUrl==='string' &&
           [node.url,node.embedUrl,node['@id']].some(v=>typeof v==='string'&&v.split(/[/?#]/).includes(code))) {
          return {rows:[{type:'video',link:node.contentUrl}]}
        }
        const rows=collect(node)
        if(rows.length) return {rows}
        for(const x of Object.values(node)) if(x && typeof x==='object') todo.push(x)
      }
    } catch(e) {}
  }
  // Only use a direct video URL if the page explicitly associates it with this post.
  const og=document.querySelector('meta[property="og:url"]')?.content||''
  const direct=document.querySelector('meta[property="og:video:secure_url"],meta[property="og:video:url"],meta[property="og:video"]')?.content
  if(og.split(/[/?#]/).includes(code) && direct && /\.mp4(?:[?]|$)/i.test(direct)) return {rows:[{type:'video',link:direct}]}
  const articles=Array.from(document.querySelectorAll('article')).filter(el=>
    Array.from(el.querySelectorAll('a[href]')).some(a=>a.pathname.split('/').includes(code)))
  if(articles.length===1 && kind!=='p') {
    const vs=articles[0].querySelectorAll('video')
    if(vs.length===1 && /^https:\/\//.test(vs[0].currentSrc)) return {rows:[{type:'video',link:vs[0].currentSrc}]}
  }
  // A blob player may not expose a direct file. Ask the same Instagram origin
  // once for this post only, in the user's own visible web session.
  if(!document.querySelector('article,video') || document.querySelector('input[type="password"]')) return {error:'page'}
  if(!allowRequest)return {error:'player'}
  return (async()=>{
    let id=0n
    for(const c of (code.length>28 ? code.slice(0,-28):code)) {
      const digit='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'.indexOf(c)
      if(digit<0) return {error:'page'}
      id=id*64n+BigInt(digit)
    }
    const abort=new AbortController()
    const timer=setTimeout(()=>abort.abort(),15000)
    try {
      const reply=await fetch('/api/v1/media/'+id.toString()+'/info/',{
        headers:{'X-IG-App-ID':'936619743392459'},credentials:'same-origin',redirect:'error',signal:abort.signal
      })
      if(reply.status===429) return {error:'wait'}
      let result=await reply.json().catch(()=>({}))
      if(/please wait|try again later|rate.limit/i.test(result.message||'')) return {error:'wait'}
      if(!reply.ok||result.require_login) return {error:'denied'}
      for(const obj of result.items||[]) {
        const rows=collect(obj)
        if(rows.length) return {rows}
      }
    } finally {clearTimeout(timer)}
    return {error:'missing'}
  })()
}
let stage="IG-START"
function reason(e) {
  const msg=String(e && e.message || e).toLowerCase()
  if(msg.includes('timeout')||msg.includes('timed out'))return '응답 시간 초과'
  if(/not supported|unsupported|not a function|undefined|unexpected token|referenceerror/.test(msg))return '스크립트 또는 앱 호환성 오류'
  if(/denied|permission|not permitted|access rights|not allowed/.test(msg))return '접근 권한 필요'
  if(/no space|storage|disk full/.test(msg))return '저장 공간 부족'
  if(/cancel/.test(msg))return '선택이 취소되었습니다'
  if(/network|internet|offline|connect/.test(msg))return '네트워크 연결 실패'
  if(/javascript|evaluation|web content|webview/.test(msg))return '웹페이지 분석 실패'
  return '처리 중 오류'
}
async function timed(p,ms) {
  let timer
  try {
    return await Promise.race([p,new Promise((_,reject)=>{
      timer=Timer.schedule(ms,false,()=>reject(new Error("timeout")))
    })])
  } finally {if(timer)timer.invalidate()}
}
async function inspect(web,q,allowRequest) {
  // A Promise is not a serializable return value in WKWebView. Return strings only.
  const expression='('+selectMedia.toString()+')('+JSON.stringify(q.code)+','+JSON.stringify(q.kind)+','+String(allowRequest)+')'
  const script=allowRequest
    ? 'void (Promise.resolve().then(()=>'+expression+').then(v=>completion(JSON.stringify(v)),()=>completion(JSON.stringify({error:"missing"}))));'
    : 'JSON.stringify('+expression+')'
  const raw=await timed(web.evaluateJavaScript(script,allowRequest),allowRequest?21000:8500)
  return typeof raw==='string'?JSON.parse(raw):raw
}
// Only an opaque, local installation identifier is stored for the Instagram preference.
// The consent for irreversible cleanup is separate and is checked only inside a-Shell.
const trustKey='MediaSave78.instagram.allowLocalHandoff'
function trustedInstall(install) {
  try {return /^[a-f0-9]{32}$/.test(install||'')&&Keychain.contains(trustKey)&&Keychain.get(trustKey)===install}
  catch(e) {return false}
}
async function instagramPermission(install) {
  if(trustedInstall(install))return 'always'
  const a=new Alert()
  a.title='Instagram 미디어 저장'
  a.message='이 게시물의 미디어 주소를 a-Shell로 보내 저장합니다. 항상 허용하면 다음부터 이 기기의 같은 연결에서는 확인을 생략합니다. 로그인 화면이 열리면 원래 게시물을 확인한 뒤 완료를 누르세요.'
  a.addAction('이번만 허용')
  a.addAction('항상 허용')
  a.addCancelAction('취소')
  const answer=await a.presentAlert()
  if(answer===0)return 'once'
  if(answer!==1)return 'cancel'
  try {
    Keychain.set(trustKey,install)
    if(trustedInstall(install))return 'always'
  } catch(e) {}
  await notice('IG-PREF','항상 허용 설정을 저장하지 못해 이번 한 번만 진행합니다.')
  return 'once'
}
async function confirmCleanup(q) {
  stage='MS-CHOICE'
  if(!/^[a-f0-9]{32}$/.test(q.id||'')||!/^[1-9][0-9]{0,8}$/.test(q.total||'')||
     !/^[1-9][0-9]{0,6}$/.test(q.saved||'')||Number(q.saved)>Number(q.total)){
    await notice('MS-CHECK','정리 요청을 확인할 수 없어 삭제하지 않았습니다.')
    return
  }
  const total=Number(q.total), earlier=total-Number(q.saved)
  const a=new Alert()
  a.title='MediaSave 파일 '+total+'개를 모두 삭제할까요?'
  a.message='나의 iPhone → a-Shell → MediaSave 바로 아래의 파일을 영구 삭제합니다. 이번에 사진 앱에 저장한 '+q.saved+'개와 이전 파일 '+earlier+'개가 대상입니다.\n\n사진 앱에 저장되지 않은 파일과 문서도 삭제됩니다. 항상 허용하면 다음부터 저장 후 같은 폴더를 묻지 않고 정리합니다. 사진 앱의 사본과 하위 폴더는 유지합니다.'
  a.addDestructiveAction('이번만 삭제')
  a.addDestructiveAction('항상 허용')
  a.addCancelAction('파일 유지')
  const answer=await a.presentAlert()
  const mode=answer===1?'always':answer===0?'once':'keep'
  Safari.open('ashellplus:python3%20~/Documents/MediaSave.py%20--clean%20'+q.id+'%20'+mode)
}
async function settings() {
  stage='MS-SETTINGS'
  const a=new Alert()
  a.title='MediaSave 7.8 설정'
  a.message='각 항목을 선택하면 해당 권한만 해제하고 다음 저장 때 다시 묻습니다. 설정 변경만으로 파일을 삭제하지 않습니다.'
  a.addAction('Instagram 전송 다시 묻기')
  a.addAction('전체 파일 삭제 다시 묻기')
  a.addAction('연결 점검')
  a.addCancelAction('닫기')
  const answer=await a.presentAlert()
  if(answer===0){
    if(Keychain.contains(trustKey))Keychain.remove(trustKey)
    await notice('설정 변경','다음 Instagram 웹 처리 때 미디어 전송을 다시 묻습니다.')
  } else if(answer===1){
    Safari.open('ashellplus:python3%20~/Documents/MediaSave.py%20--cleanup-ask')
  }
  return answer===2
}

async function load(q,page,automatic) {
  stage='IG-LOAD'
  const web=new WebView()
  web.shouldAllowRequest=req=>/^(?:https:\/\/|about:blank$|blob:https:\/\/www[.]instagram[.]com\/)/i.test(req.url)
  await timed(web.loadURL(page),35000)
  stage='IG-PREVIEW'
  let result
  try {result=await inspect(web,q,false)}catch(e){}
  if(result?.rows?.some(x=>trusted(x.link)))return result
  stage='IG-VIEW'
  await web.present()
  stage='IG-CONFIRM'
  if(!automatic&&!await notice("게시물을 확인했나요?","공유한 영상이나 사진이 보였으면 저장을 진행하세요. 로그인 또는 일시 제한 화면이면 취소하세요.","저장 진행",true))return null
  stage='IG-READ'
  result=await inspect(web,q,false)
  if(result?.rows?.some(x=>trusted(x.link)))return result
  if(result?.error==='player') {
    stage='IG-INFO'
    result=await inspect(web,q,true)
  }
  return result
}
async function start(){
  const q=args.queryParameters||{}

  if(q.mode==='clean'){await confirmCleanup(q);return}
  if(q.check!=='1'&&!q.code&&!await settings())return
  if(q.check==='1'||!q.code){
    stage='IG-ENGINE'
    const w=new WebView()
    await timed(w.loadHTML('<html><body>Test</body></html>'),10000)
    const test=await inspect(w,{code:'Probe',kind:'reel'},false)
    if(test?.error!=='page')throw Error('javascript')
    const cb=await inspect(w,{code:'Probe',kind:'reel'},true)
    if(cb?.error!=='page'||!Data.fromString('ok').toBase64String().startsWith('b2s'))throw Error('javascript')
    if(await notice("MediaSaveIG78 · 웹 분석 정상","a-Shell로 돌아가 폴더 쓰기를 점검합니다. Scriptable은 폴더에 접근하지 않습니다.","연결 점검",true))
      Safari.open('ashellplus:python3%20~/Documents/MediaSave.py%20--ig-folder-test')
    return
  }
  if(!/^[0-9a-f]{32}$/.test(q.job||'')||!/^[0-9a-f]{32}$/.test(q.install||'')){
    await notice("IG-JOB","a-Shell의 MediaSave.py를 7.8로 대치한 뒤 ‘앨범에 저장’으로 다시 공유하세요.")
    return
  }
  if(!/^[A-Za-z0-9_-]{3,56}$/.test(q.code)||!['p','tv','reel'].includes(q.kind))return
  const page='https://www.instagram.com/'+q.kind+'/'+q.code+'/'
  stage='IG-PERMISSION'
  const consent=await instagramPermission(q.install)
  if(consent==='cancel')return
  const result=await load(q,page,consent==='always')
  if(result===null)return
  if(!result){await notice('IG-READ','게시물 정보를 읽지 못했습니다.');return}
  const rows=(result.rows||[]).filter(x=>trusted(x.link)&&(x.type==='video'||(q.kind==='p'&&x.type==='image')))
  if(!rows.length){
    const messages={wait:"요청 제한이 표시되었습니다. 반복 실행을 중단하세요.",page:"공유한 게시물의 화면을 확인하지 못했습니다. 로그인 후 다른 화면으로 이동했다면 원래 게시물을 다시 공유하세요.",denied:"Instagram에서 파일 정보에 대한 접근을 허용하지 않았습니다."}
    const label={wait:'LIMIT',denied:'DENIED',page:'PAGE'}[result.error]||'NOFILE'
    await notice('IG-'+label,messages[result.error]||"재생 가능한 웹 영상이라도 직접 저장할 파일 주소가 제공되지 않을 수 있습니다. Instagram의 다운로드 기능이 있는지 확인하세요.")
    return
  }

  stage='IG-HANDOFF'
  const items=rows.slice(0,20).map(r=>[r.type,r.link])
  const raw=JSON.stringify({code:q.code,kind:q.kind,job:q.job,items})
  const data=Data.fromString(raw).toBase64String().replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')
  if(!/^[a-zA-Z0-9_-]{1,96000}$/.test(data)){
    await notice('IG-SIZE','미디어 주소 목록이 너무 길어 전달하지 않았습니다.')
    return
  }
  Safari.open('ashellplus:python3%20~/Documents/MediaSave.py%20--ig-receive%20'+data)
}
try {await start()} catch(e) {
  await notice(stage+' · '+reason(e),'작업을 계속할 수 없습니다. 이 화면의 오류 코드만 확인하세요.')
}
Script.complete()
