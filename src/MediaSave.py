"""MediaSave for a-Shell. 8.1 Beta 3 · optional Instagram web view in MediaSaveIG78."""
import base64
import html
import json
import os
from pathlib import Path
import re
import shutil
import shlex
import sys
import tempfile
import time
import urllib.parse as up
import urllib.request as ur
from datetime import datetime
from uuid import uuid4

WEB_FLAG = Path.home() / 'Documents' / '.mediasave-ig-web-first'
ROOT = Path.home() / 'Documents' / 'MediaSave'
UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 Version/18.5 Mobile/15E148 Safari/604.1'
IG = 'https://www.instagram.com/'
# Optional, read-only Netscape cookie files. No browser access or cookie export.
from http.cookiejar import Cookie, CookieJar, DefaultCookiePolicy
from contextlib import contextmanager
SESSION_DIR = Path.home() / 'Documents' / 'MediaSaveSessions'
SITES = {'X':('x.txt','x.com'), 'IG':('instagram.txt','instagram.com'),
         'YT':('youtube.txt','youtube.com')}

class SessionError(ValueError):
    pass

class Quiet:
    def debug(self,*args,**kw): pass
    def warning(self,*args,**kw): pass
    def error(self,*args,**kw): pass

def session(site):
    filename,base=SITES[site]
    path=SESSION_DIR/filename
    if SESSION_DIR.is_symlink() or path.is_symlink():
        raise SessionError('세션에는 일반 파일만 사용할 수 있습니다.')
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size>1024*1024:
        raise SessionError(filename+' 파일 크기 또는 종류를 확인하세요.')
    jar=CookieJar(policy=DefaultCookiePolicy(strict_ns_domain=DefaultCookiePolicy.DomainStrictNonDomain))
    try:
        rows=path.read_text(encoding='utf-8-sig').splitlines()
        for row in rows:
            row=row.removeprefix('#HttpOnly_')
            if not row.strip() or row.startswith('#'): continue
            domain,subs,scope,secure,until,name,value=row.split('\t',6)
            domain=domain.lower()
            if domain not in (base,'.'+base,'www.'+base,'api.'+base,'i.'+base):
                raise SessionError(filename+'에 다른 사이트 정보가 있습니다. 해당 사이트 전용 파일만 사용하세요.')
            if (not scope.startswith('/') or subs not in ('TRUE','FALSE') or secure not in ('TRUE','FALSE')
                or not re.fullmatch(r'[A-Za-z0-9_.-]+',name) or re.search(r'[\x00-\x1f\x7f;]',value)):
                raise ValueError()
            expires=int(until or '0')
            include=subs=='TRUE' and domain.lstrip('.')==base
            cookie=Cookie(0,name,value,None,False,('.' if include else '')+domain.lstrip('.'),
                          include,include,scope,True,True,expires or None,not expires,None,None,{})
            if value and not cookie.is_expired():
                jar.set_cookie(cookie)
    except SessionError:
        raise
    except (OSError,ValueError,OverflowError):
        raise SessionError(filename+'을 읽을 수 없습니다. Netscape cookies.txt 형식인지 확인하세요.') from None
    def names(host):
        req=ur.Request('https://'+host+'/')
        jar.add_cookie_header(req)
        return {item.split('=',1)[0] for item in req.get_header('Cookie','').split('; ')}
    n=names('www.'+base)
    if site=='X':
        ok={'auth_token','ct0'} <= (names('api.x.com') & names('x.com'))
    elif site=='IG':
        ok='sessionid' in n
    else:
        ok='LOGIN_INFO' in n and n.intersection({'SAPISID','__Secure-1PAPISID','__Secure-3PAPISID'})
    if not ok:
        raise SessionError(filename+'의 필수 로그인 정보가 없거나 만료되었습니다.')
    return jar

def status():
    if SESSION_DIR.is_symlink():
        raise SessionError('세션 폴더 위치를 확인하세요.')
    SESSION_DIR.mkdir(parents=True,exist_ok=True,mode=0o700)
    for site in SITES:
        try:
            print(site,'·', '세션 파일 확인' if session(site) else '비로그인')
        except SessionError as e:
            print(site,'·',e)
    print('파일 형식만 확인했습니다. 실제 로그인과 게시물 권한은 서비스가 판단합니다.')

@contextmanager
def client(config,jar):
    from yt_dlp import YoutubeDL
    with YoutubeDL(dict(config,logger=Quiet())) as y:
        if jar:
            y.cookiejar.set_policy(DefaultCookiePolicy(strict_ns_domain=DefaultCookiePolicy.DomainStrictNonDomain))
            for cookie in jar:
                y.cookiejar.set_cookie(cookie)
        yield y

def ig_account(key,jar):
    from yt_dlp.extractor.instagram import InstagramIE, _id_to_pk
    with client(opts(),jar) as y:
        ie=InstagramIE(y)
        if not ie._is_logged_in:
            return []
        pk=str(_id_to_pk(key))
        obj=ie._download_json(ie._API_BASE_URL+'/media/'+pk+'/info/',key,headers=ie._api_headers)
        for item in obj.get('items') or []:
            if str(item.get('pk') or item.get('id') or '').split('_')[0]==pk or item.get('code')==key:
                return ig_items(item)
    return []


def parse(text):
    for raw in re.findall(r'https?://[^\s<>"\u200b]+', html.unescape(text), re.I):
        try:
            u = up.urlsplit(raw.rstrip(".,!?)]}’'…。"))
            host = u.hostname or ''
        except ValueError:
            continue
        if u.username is not None or ':' in u.netloc:
            continue
        host = re.sub(r'^(?:www|mobile|m|music)\.', '', host)
        path = u.path
        if host in ('x.com','twitter.com'):
            m = re.fullmatch(r'/(?:[\w]+/status(?:es)?|i/web/status)/(\d{1,22})(?:/(?:photo|video)/\d+)?/?',path)
            if m:
                return 'X', m[1], 'https://x.com/i/status/'+m[1]
        if host == 'instagram.com':
            m = re.fullmatch(r'/(?:(?!share/)[\w.]+/)?(p|reels?|tv)/([\w-]{3,56})/?', path, re.ASCII)
            if m:
                return 'IG',m[2],IG+('reel' if m[1]=='reels' else m[1])+'/'+m[2]+'/'
            if re.fullmatch(r'/share/(?:reel/|p/)?[\w-]+/?', path, re.ASCII):
                return 'IGshare','',IG+path[1:]
        if host in ('youtu.be','youtube.com'):
            key = path.strip('/') if host=='youtu.be' else (
                up.parse_qs(u.query).get('v',[''])[0] if path=='/watch'
                else path[8:].strip('/') if path.startswith('/shorts/') else '')
            if re.fullmatch('[A-Za-z0-9_-]{11}',key):
                return 'YT',key,'https://www.youtube.com/watch?v='+key
    raise ValueError('X 게시물, Instagram 릴스·게시물 또는 YouTube 쇼츠 링크를 공유해 주세요.')

class Trusted(ur.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        check(newurl)
        return super().redirect_request(req,fp,code,msg,hdrs,newurl)

def check(url):
    u=up.urlsplit(url)
    if u.scheme!='https' or u.username is not None or u.port not in (443,None) or not any(
        u.hostname==domain or (u.hostname or '').endswith('.'+domain)
        for domain in ('instagram.com','cdninstagram.com','fbcdn.net','twimg.com')):
        raise ValueError('미디어 주소를 확인할 수 없습니다.')

def fetch(url, referer=IG, data=None, headers=None):
    check(url)
    req=ur.Request(url,data=data,headers={'User-Agent':UA,'Referer':referer,**(headers or {})})
    return ur.build_opener(Trusted()).open(req,timeout=30)

def best(items):
    return max((i for i in items or [] if i.get('url')),key=lambda i:
        (i.get('bitrate') or i.get('bit_rate') or 0,(i.get('width') or 0)*(i.get('height') or 0)),default={}).get('url')

def x_items(status):
    rows=(status.get('extended_entities') or {}).get('media') or status.get('mediaDetails') or []
    out=[]
    for row in rows:
        if row.get('type')=='photo':
            url=row.get('media_url_https')
            if url:
                out.append(('image',url.split('?')[0]+':orig',url))
        elif row.get('type') in ('video','animated_gif'):
            url=best([v for v in row.get('video_info',{}).get('variants',[]) if v.get('content_type')=='video/mp4'])
            if url:
                out.append(('video',url,None))
    return out

def x_media(key,jar=None):
    from yt_dlp.extractor.twitter import TwitterIE
    for api in (('graphql',) if jar else ('syndication','graphql')):
        try:
            with client(opts(extractor_args={'twitter':{'api':[api]}}),jar) as y:
                ie=TwitterIE(y)
                ie.initialize()
                rows=x_items(ie._extract_status(key))
                if rows:
                    return rows
        except Exception:
            pass
    return []

def ig_items(post):
    rows=post.get('carousel_media') or [e['node'] for e in (post.get('edge_sidecar_to_children') or {}).get('edges',[])] or [post]
    out=[]
    for item in rows:
        video=best(item.get('video_versions')) or item.get('video_url')
        picture=best((item.get('image_versions2') or {}).get('candidates')) or item.get('display_url')
        if video:
            out.append(('video',video,None))
        elif picture and not item.get('is_video') and str(item.get('media_type'))!='2' and item.get('product_type')!='clips':
            out.append(('image',picture,None))
    return out

class SlowDown(Exception):
    pass

def ig_media(key,url):
    # Restrict results to the requested post, including carousel children.
    try:
        with fetch(url) as r:
            page=r.read(12000000).decode('utf-8','replace')
        for body in re.findall(r'<script\b[^>]*>(.*?)</script>',page,re.S|re.I):
            try:
                stack=[json.loads(body)]
            except ValueError:
                continue
            while stack:
                node=stack.pop()
                if isinstance(node,list):
                    stack.extend(node)
                elif isinstance(node,dict):
                    if key in (node.get('code'),node.get('shortcode')):
                        rows=ig_items(node)
                        if rows:
                            return rows
                    stack.extend(node.values())
        # Accept a public video only when canonical metadata identifies this post.
        # A reel's og:image is its cover and must never replace the video.
        from html.parser import HTMLParser
        tags={}
        class Meta(HTMLParser):
            def handle_starttag(self, tag, attrs):
                if tag=='meta':
                    a=dict(attrs)
                    if a.get('property') and a.get('content'):
                        tags.setdefault(a['property'],a['content'])
        Meta().feed(page)
        candidate=tags.get('og:video:secure_url') or tags.get('og:video:url') or tags.get('og:video')
        if candidate and parse(tags.get('og:url',''))[:2]==('IG',key):
            check(candidate)
            if up.urlsplit(candidate).path.lower().endswith('.mp4'):
                return [('video',candidate,None)]
    except ur.HTTPError as ex:
        if http_limit(ex): raise SlowDown() from None
        if ex.code in (401,403): return []
    except Exception:
        pass
    try:
        from yt_dlp.extractor.instagram import _id_to_pk
        name='PolarisLoggedOutDesktopWWWPostRootContentQuery'
        data=up.urlencode({'variables':json.dumps({'media_id':str(_id_to_pk(key))}),
                           'doc_id':'27130156389949648','fb_api_req_friendly_name':name}).encode()
        with fetch(IG+'api/graphql',url,data,{'X-IG-App-ID':'936619743392459',
                   'X-FB-Friendly-Name':name,'X-Requested-With':'XMLHttpRequest'}) as r:
            payload=json.loads(r.read(12000000))
            if isinstance(payload,dict) and limited_message(str(payload.get('message','')).lower()):
                raise SlowDown()
            post=payload['data']['xig_polaris_media']['if_not_gated_logged_out']
        if post.get('code',key)==key:
            return ig_items(post)
    except SlowDown:
        raise
    except ur.HTTPError as ex:
        if http_limit(ex): raise SlowDown() from None
    except Exception:
        pass
    return []

def suffix(path,kind):
    with path.open('rb') as f:
        b=f.read(32)
    if kind=='video' and b[4:8]==b'ftyp':
        return '.mp4'
    if kind=='image':
        if b.startswith(b'\xff\xd8\xff'): return '.jpg'
        if b.startswith(b'\x89PNG\r\n\x1a\n'): return '.png'
        if b[8:12]==b'WEBP': return '.webp'
        if b[4:12]==b'ftypavif': return '.avif'
    raise ValueError('파일 형식이 올바르지 않습니다.')

STATUS_RGB = (182, 216, 11)


def terminal_output():
    # a-Shell's embedded Python can report a non-TTY even in the app.
    return (sys.platform == 'ios' or '/Containers/Data/Application/' in str(ROOT)
            or getattr(sys.stdout, 'isatty', lambda: False)())


def status_text(phrase):
    """Color just the status phrase, restoring the normal foreground before any details."""
    if not terminal_output() or os.getenv('NO_COLOR') or os.getenv('TERM') == 'dumb':
        return phrase
    red, green, blue = STATUS_RGB
    return f'\033[38;2;{red};{green};{blue}m{phrase}\033[39m'


class DownloadProgress:
    """Show one transfer at a time. Only the caller can confirm a whole post."""
    def __init__(self, label='영상'):
        self.label = label
        self.position = ''
        self.inline = terminal_output()
        self.last = ''
        self.next_update = 0

    def _show(self, message, final=False):
        message = self.position + message
        if self.inline:
            print('\r' + message + '\033[K', end='\n' if final else '', flush=True)
        else:
            print(message, flush=True)

    def update(self, received, total=None, estimate=None):
        now = time.monotonic()
        if now < self.next_update:
            return
        # Reserve 100% for the end of the transfer, including unknown lengths.
        size = total or estimate
        if size and size > 0:
            percent = min(99, int(100 * received / size))
            value = ('' if total else '약 ') + f'{percent}%'
        elif received < 1000:
            value = f'{received} B'
        elif received < 1_000_000:
            value = f'{received / 1000:.1f} KB'
        else:
            value = f'{received / 1_000_000:.1f} MB'
        if value == self.last:
            return
        self.next_update = now + (0.25 if self.inline else 2)
        self.last = value
        phase = status_text(f'{self.label} 다운로드 중')
        self._show(f'{phase}… {value}')

    def close(self, success=False):
        if success:
            self._show(f'{self.label} 다운로드 · 100%', final=True)
        elif self.inline and self.last:
            print(flush=True)
        self.position = ''
        self.last = ''
        self.next_update = 0

    def hook(self, event):
        # Never print yt-dlp's raw event, which may contain media URLs and cookies.
        status = event.get('status')
        info = event.get('info_dict') or {}
        index = info.get('playlist_index')
        count = info.get('playlist_count') or info.get('n_entries')
        if isinstance(index, int) and isinstance(count, int) and 1 <= index <= count and count > 1:
            self.position = f'{index}/{count} '
        if status == 'downloading':
            self.update(event.get('downloaded_bytes') or 0, event.get('total_bytes'),
                        event.get('total_bytes_estimate'))
        elif status in ('finished', 'error'):
            self.close(success=status == 'finished')


def report_downloads(saved, expected):
    if expected and saved < expected:
        print(f'일부 다운로드 성공 · {expected}개 중 {saved}개', flush=True)
    else:
        print(status_text('다운로드 완료'), f'· {saved}개', flush=True)


def download(row,tmp,referer,index=1,count=1):
    kind,url,backup=row
    label = '사진' if kind == 'image' else '영상'
    position = f'{index}/{count} ' if count > 1 else ''
    progress = DownloadProgress(label)
    for link in (url,backup):
        if not link: continue
        progress.position = position
        if link != url:
            print(f'{position}{label} · 다시 시도 중…', flush=True)
        try:
            with fetch(link,referer) as r, tmp.open('wb') as f:
                length = r.headers.get('Content-Length')
                total = int(length) if length else None
                received = 0
                while chunk := r.read(64 * 1024):
                    received += f.write(chunk)
                    if not total or received < total:
                        progress.update(received, total)
                if total is not None and received != total:
                    raise IOError('미완료')
            ext = suffix(tmp,kind)
        except Exception:
            progress.close()
            if not backup or link==backup: raise
        else:
            progress.close(success=True)
            return ext

def opts(**kw):
    return dict(quiet=True,no_warnings=True,noprogress=True,cachedir=False,
                socket_timeout=25,retries=2,noplaylist=True,**kw)

# The Photos shortcut handles a single MP4. On iOS yt-dlp cannot reliably
# launch an external muxer, so keep extraction/download in the existing client
# and use a-Shell's built-in ffmpeg via os.system only for local, fixed names.
class YouTubeError(RuntimeError):
    pass

def yt_number(value):
    try:
        n=float(value)
        return n if 0<n<1e12 else 0
    except (TypeError,ValueError,OverflowError):
        return 0

def yt_codec(fmt):
    name=str(fmt.get('vcodec') or '').lower()
    for label,prefixes in (('H.264',('avc1','avc3','h264')),
                           ('HEVC',('hvc1','hev1','hevc','h265')),
                           ('VP9',('vp9','vp09')),('AV1',('av01','av1'))):
        if name.startswith(prefixes):
            return label
    return '기타'

def yt_aac(fmt):
    return str(fmt.get('acodec','')).lower().startswith(('mp4a','aac'))

def yt_hdr(fmt):
    return str(fmt.get('dynamic_range','')).upper().startswith(('HDR','HLG','DV'))

def yt_size(fmt):
    return tuple(int(yt_number(fmt.get(x))) for x in ('width','height'))

def yt_pixels(fmt):
    w,h=yt_size(fmt)
    return w*h

def yt_has_audio(fmt):
    return fmt.get('acodec') not in (None,'','none')

def yt_video_rank(fmt):
    # Pixel count is invariant under rotation. Never cap Shorts by height.
    # Keep native codecs for lossless remuxing when resolution and fps tie.
    codec=yt_codec(fmt)
    return (yt_pixels(fmt),round(yt_number(fmt.get('fps'))),
            yt_hdr(fmt),yt_number(fmt.get('source_preference'))>=90,
            codec in ('H.264','HEVC'),codec=='VP9',
            yt_number(fmt.get('vbr')) or max(0,yt_number(fmt.get('tbr'))-yt_number(fmt.get('abr'))),
            fmt.get('protocol') in ('https','http'),yt_has_audio(fmt) and yt_aac(fmt))

def yt_audio_rank(fmt):
    note=str(fmt.get('format_note') or '').lower()
    return (int(fmt.get('language_preference') or 0),'original' in note,
            'drc' not in note,yt_aac(fmt),
            yt_number(fmt.get('abr')) or yt_number(fmt.get('tbr')),
            yt_number(fmt.get('asr')),fmt.get('protocol') in ('https','http'))

def yt_formats(info):
    if not info or info.get('is_live') or info.get('live_status') in ('is_live','is_upcoming'):
        raise YouTubeError('YT-FORMAT · 재생 가능한 일반 동영상 또는 쇼츠를 공유하세요.')
    available=[]
    for fmt in info.get('formats') or [info]:
        if (not fmt.get('url') or fmt.get('has_drm') or fmt.get('is_live')
                or (fmt.get('preference') or 0)<=-10  # yt-dlp marks truncated streams
                or fmt.get('protocol') in ('mhtml','images') or fmt.get('ext')=='mhtml'):
            continue
        available.append(fmt)
    videos=sorted((f for f in available if f.get('vcodec')!='none' and yt_pixels(f)),
                  key=yt_video_rank,reverse=True)
    if not videos:
        raise YouTubeError('YT-FORMAT · 해상도를 확인할 수 있는 영상이 없습니다. 공개 범위와 yt-dlp 버전을 확인하세요.')
    # Never silently fall back to a 360p progressive file after a merge error.
    top=[f for f in videos if yt_pixels(f)==yt_pixels(videos[0])]
    audio=sorted((f for f in available if yt_has_audio(f) and f.get('vcodec')=='none'),
                 key=yt_audio_rank,reverse=True)
    if not audio:
        # A muxed file can supply sound ONLY. Its video is never mapped here.
        audio=sorted((f for f in videos if yt_has_audio(f)),key=yt_audio_rank,reverse=True)
    return top,audio

def yt_mp4(path):
    # Read only the ISO BMFF headers. No ffprobe redirection, subprocess or
    # whole-video read. Check real dimensions, samples and sound before handoff.
    with path.open('rb') as stream:
        def read(offset,count):
            stream.seek(offset)
            data=stream.read(count)
            if len(data)!=count:
                raise ValueError()
            return data
        def number(offset,count=4):
            return int.from_bytes(read(offset,count),'big')
        def boxes(start,end):
            while start+8<=end:
                n=number(start)
                typ=read(start+4,4)
                header=8
                if n==1:
                    n=number(start+8,8)
                    header=16
                elif n==0:
                    n=end-start
                if n<header or start+n>end:
                    raise ValueError()
                yield typ,start+header,start+n
                start+=n
        def box(bounds,name):
            for typ,start,end in boxes(*bounds):
                if typ==name:
                    return start,end
            raise ValueError()
        root=(0,path.stat().st_size)
        box(root,b'ftyp')
        a,b=box(root,b'mdat')
        if a>=b:
            raise ValueError()
        found={}
        for typ,start,end in boxes(*box(root,b'moov')):
            if typ!=b'trak':
                continue
            mdia=box((start,end),b'mdia')
            kind=read(box(mdia,b'hdlr')[0]+8,4)
            if kind not in (b'vide',b'soun'):
                continue
            stbl=box(box(mdia,b'minf'),b'stbl')
            stsd,limit=box(stbl,b'stsd')
            if stsd+16>limit:
                raise ValueError()
            codec=read(stsd+12,4)
            mdhd=box(mdia,b'mdhd')[0]
            version=number(mdhd,1)
            scale=mdhd+(20 if version==1 else 12)
            seconds=number(scale+4,8 if version==1 else 4)/max(1,number(scale))
            samples=number(box(stbl,b'stsz')[0]+8)
            if seconds<=0 or not samples:
                raise ValueError()
            if kind==b'vide':
                if stsd+44>limit or codec not in (b'avc1',b'hvc1'):
                    raise ValueError()
                w,h=number(stsd+40,2),number(stsd+42,2)
                found.update(width=w,height=h,codec='HEVC' if codec==b'hvc1' else 'H.264',
                             fps=round(samples/seconds,2),video_seconds=seconds)
            elif codec==b'mp4a':
                found.update(audio_seconds=seconds)
        if not all(found.get(k) for k in ('width','height','fps','audio_seconds')):
            raise ValueError()
        return found

def yt_inspect(path,fmt,duration):
    try:
        result=yt_mp4(path)
        if sorted((result['width'],result['height']))!=sorted(yt_size(fmt)):
            return None
        v,a=result['video_seconds'],result['audio_seconds']
        if abs(v-a)>max(1.5,0.01*v) or min(v,a)+max(2,0.01*duration)<duration:
            return None
        return result
    except (ValueError,FileNotFoundError,OverflowError):
        return None

def yt_encoders(fmt,apple):
    codec=yt_codec(fmt)
    if codec in ('H.264','HEVC'):
        yield 'copy', '-c:v copy'+(' -tag:v hvc1' if codec=='HEVC' else '')
        return
    hdr=yt_hdr(fmt)
    if apple:
        # VideoToolbox on iPhone accepts a target bitrate. Preserve dimensions
        # and frame timing. No fixed 1080p, 30fps or 4K ceiling.
        fps=min(240,yt_number(fmt.get('fps')) or 30)
        rate=max(2500,int(yt_pixels(fmt)*max(fps,24)*0.00020))
        hevc='-c:v hevc_videotoolbox -b:v %dk -tag:v hvc1 '%rate
        if hdr:
            yield 'hevc',hevc+'-pix_fmt p010le -profile:v main10'
        else:
            yield 'hevc',hevc+'-pix_fmt yuv420p'
            yield 'avc','-c:v h264_videotoolbox -b:v %dk -pix_fmt yuv420p'%(rate*3//2)
    elif hdr:
        yield 'hevc','-c:v libx265 -preset veryfast -crf 16 -pix_fmt yuv420p10le -tag:v hvc1'
    else:
        yield 'avc','-c:v libx264 -preset veryfast -crf 15 -threads 2 -pix_fmt yuv420p'

def yt_on_apple():
    return sys.platform in ('ios','darwin') or '/Containers/Data/Application/' in str(ROOT) or bool(os.getenv('SHORTCUTS'))

def yt_build(folder,video,audio,duration):
    # With separate streams map sound from input 1 even if it also has video.
    split=audio is not None
    sound=audio if split else video
    src=folder/'video.src'
    if not split and yt_aac(video):
        verified=yt_inspect(src,video,duration)
        if verified:
            return src,verified,'원본 MP4'
    if split:
        print('영상과 음성 합치는 중…', flush=True)
    output=folder/'result.mp4'
    # Use only trusted temporary paths. Never change the process working
    # directory, which a-Shell may share between running commands.
    inputs='-protocol_whitelist file -threads 2 -i '+shlex.quote(str(src))
    if split:
        inputs+=' -protocol_whitelist file -i '+shlex.quote(str(folder/'audio.src'))
    maps='-map 0:v:0 -map '+('1' if split else '0')+':a:0'
    acodec='-c:a copy' if yt_aac(sound) else '-c:a aac -b:a 256k'
    for mode,encoder in yt_encoders(video,yt_on_apple()):
        if mode!='copy':
            print('YT · 사진 앱용으로 같은 해상도에서 변환 중…',flush=True)
        output.unlink(missing_ok=True)
        command=' '.join(('ffmpeg -nostdin -hide_banner -loglevel error -xerror -y',
                          inputs,maps,encoder,acodec,'-movflags +faststart',shlex.quote(str(output))))
        if os.system(command)!=0:
            continue
        verified=yt_inspect(output,video,duration)
        if verified:
            return output,verified,('영상 재인코딩 없음' if mode=='copy' else yt_codec(video)+' 변환')
    output.unlink(missing_ok=True)
    return None

def yt_fetch(y,folder,name,info,fmt,progress):
    target=folder/name
    progress.label = '음성' if name == 'audio.src' else '영상'
    # A failed format must never leave a partial file for a different format.
    with tempfile.TemporaryDirectory(dir=folder) as td:
        path=Path(td)/'stream'
        track={k:info[k] for k in ('id','title','extractor','extractor_key','duration') if k in info}
        track.update(fmt)
        try:
            result=y.dl(str(path),track)
            success=result[0] if isinstance(result,tuple) else result
            if not success or not path.is_file() or path.stat().st_size==0:
                return False
            path.replace(target)
            return True
        except Exception as exc:
            if reason(exc) in LOCAL or throttled(exc):
                raise
            return False
        finally:
            # Some downloaders abort without sending a final hook.
            progress.close()

def yt_quality(saved=None):
    # Persist only the quality of the last finished MP4. No titles, links,
    # identifiers, cookies or other account data go into this diagnostic.
    try:
        directory=private_area(PREFS)
        path=directory/'yt-quality.txt'
        if saved is not None:
            with tempfile.NamedTemporaryFile(mode='w',dir=directory,encoding='utf-8',delete=False) as f:
                f.write(saved)
            os.replace(f.name,path)
        elif path.is_file() and not path.is_symlink() and path.stat().st_size<=512:
            return path.read_text(encoding='utf-8').strip()
    except (OSError,UnicodeError):
        pass
    return ''

def youtube_video(url,folder,jar):
    folder=folder.resolve()
    progress = DownloadProgress()
    config=opts(format='bv*/b',fixup='never',hls_prefer_native=True,overwrites=True,
                progress_hooks=[progress.hook],
                skip_unavailable_fragments=False,fragment_retries=2,js_runtimes={'node':{}})
    if not jar:
        config.update(extractor_args={'youtube':{'player_client':['default','android_vr']}})
    with client(config,jar) as y:
        info=y.extract_info(url,download=False)
        videos,audios=yt_formats(info)
        duration=yt_number(info.get('duration'))
        w,h=yt_size(videos[0])
        size=f'{w}×{h}'
        print('YT · 제공된 최고 해상도',size,flush=True)
        error='YT-VIDEO · '+size+' 영상을 받지 못했습니다. 접근 권한과 yt-dlp 버전을 확인하세요.'
        audio=None
        audio_list=iter(audios)
        for video in videos:
            print('YT ·',yt_codec(video),'영상 요청 중…',flush=True)
            if not yt_fetch(y,folder,'video.src',info,video,progress):
                continue
            combined=yt_has_audio(video)
            if not combined and not audio:
                print('YT · 음성 요청 중…',flush=True)
                audio=next((a for a in audio_list if yt_fetch(y,folder,'audio.src',info,a,progress)),None)
                if not audio:
                    error='YT-AUDIO · '+size+' 영상에 합칠 음성을 받지 못했습니다.'
                    continue
            result=yt_build(folder,video,None if combined else audio,duration)
            if not result:
                error='YT-MP4 · '+size+' 영상의 병합·변환 또는 음성 확인에 실패했습니다. a-Shell 일반판과 여유 공간을 확인하세요.'
                continue
            path,verified,method=result
            target=folder/'clip-001.mp4'
            path.replace(target)
            line=('{width}×{height} · {fps:g}fps · {codec} + AAC · '.format(**verified)+method)
            if min(w,h)<720:
                line+=' · 현재 제공된 최고 해상도가 720p 미만입니다.'
            print('YT-OK ·',line,flush=True)
            yt_quality(line)
            return [target]
        raise YouTubeError(error+' 저화질로 대체하지 않았습니다.')

def videos(url,folder,site,jar=None):
    if site=='YT':
        return youtube_video(url,folder,jar)
    progress = DownloadProgress()
    fmt='b[ext=mp4][vcodec^=avc1][protocol=https]/b[ext=mp4][protocol=https]/b[ext=mp4]'
    config=opts(outtmpl=str(folder/'clip-%(autonumber)03d.%(ext)s'),format=fmt,
                fixup='never',hls_prefer_native=True,overwrites=True,progress_hooks=[progress.hook])
    if site=='IG':
        config.update(retries=0,extractor_retries=0,fragment_retries=0)
    try:
        with client(config,jar) as y:
            y.extract_info(url,download=True)
    except Exception as exc:
        if site=='IG' and throttled(exc): raise SlowDown() from None
        if not list(folder.glob('clip-*.mp4')):
            raise
    finally:
        progress.close()
    return sorted(folder.glob('clip-*.mp4'))

# MediaSave7 is the fixed, non-share-sheet receiver for album delivery.
LEGACY_NAME = 'MediaSave7'

def shortcut_name(value):
    import unicodedata
    if not isinstance(value,str):
        raise ValueError()
    name=unicodedata.normalize('NFC',value.strip())
    if not name or len(name)>128 or re.search(r'[\x00-\x1f\x7f-\x9f\u2028\u2029]',name):
        raise ValueError()
    return name

# Only a completed Shortcuts save can create a one-time cleanup authorization.
# The user chooses in Scriptable. All file operations stay in a-Shell.
import stat
PREFS = Path.home() / 'Library' / 'Application Support' / 'MediaSave78'
TASKS = Path.home() / 'Library' / 'Caches' / 'MediaSave78'
TASK_TTL = 1800
TAG_RX = re.compile(r'MS8_[0-9a-f]{32}_')
FILE_RX = re.compile(r'MS8_[0-9a-f]{32}_[0-9]{3,6}[.](mp4|jpg|png|webp|avif)')
POST_RX = re.compile(r'https://(?:x[.]com/[A-Za-z0-9_]+/status/[0-9]{1,22}|www[.]instagram[.]com/(?:p|reel|tv|share(?:/reel|/p)?)/[A-Za-z0-9_-]+/?|www[.]youtube[.]com/(?:shorts/|watch[?]v=)[A-Za-z0-9_-]{11})')

def private_area(directory):
    if directory.is_symlink():
        raise PermissionError()
    directory.mkdir(parents=True,mode=0o700,exist_ok=True)
    if not directory.is_dir() or directory.is_symlink():
        raise PermissionError()
    return directory

def installation_id():
    f=private_area(PREFS)/'installation'
    if not f.exists():
        with f.open('x',encoding='ascii') as stream:
            stream.write(uuid4().hex)
    if f.is_symlink() or not f.is_file() or f.stat().st_size!=32:
        raise ValueError()
    value=f.read_text(encoding='ascii')
    if not re.fullmatch('[a-f0-9]{32}',value):
        raise ValueError()
    return value

def folder_id():
    if ROOT != Path.home()/'Documents'/'MediaSave' or ROOT.is_symlink() or ROOT.parent.is_symlink():
        raise PermissionError()
    s=ROOT.lstat()
    if not stat.S_ISDIR(s.st_mode):
        raise PermissionError()
    return [s.st_dev,s.st_ino]

def remember_cleanup(identity):
    # Bind consent to this particular MediaSave directory, not to an arbitrary path.
    if folder_id()!=identity:
        raise PermissionError()
    area=private_area(PREFS)
    temp=area/(uuid4().hex+'.pref')
    try:
        with temp.open('x',encoding='utf8') as f:
            json.dump({'v':1,'folder':identity,'mode':'all-direct-files'},f)
        temp.replace(area/'allow-cleanup.json')
    finally:
        temp.unlink(missing_ok=True)

def cleanup_enabled():
    try:
        f=private_area(PREFS)/'allow-cleanup.json'
        if f.is_symlink() or not f.is_file() or f.stat().st_size>512:
            return False
        return json.loads(f.read_text())=={'v':1,'folder':folder_id(),'mode':'all-direct-files'}
    except (ValueError,OSError):
        return False

def ask_cleanup_again():
    f=private_area(PREFS)/'allow-cleanup.json'
    if f.is_symlink():
        raise PermissionError()
    f.unlink(missing_ok=True)
    print('전체 파일 삭제 · 항상 허용을 해제했습니다. 다음 저장 때 다시 묻습니다.')

def signature(s):
    # Reading a photo can change atime, which is deliberately excluded.
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns] if stat.S_ISREG(s.st_mode) else None

def snapshot():
    identity=folder_id()
    items={}
    for p in ROOT.iterdir():
        try:
            sig=signature(p.lstat())
        except FileNotFoundError:
            continue
        if sig is not None:
            items[p.name]=sig
    if identity!=folder_id():
        raise PermissionError()
    return identity,items

def active_tags():
    active=set()
    for f in private_area(TASKS).iterdir():
        if not re.fullmatch(r'[a-f0-9]{32}[.](?:pending|choice|busy)',f.name):
            continue
        try:
            if f.is_symlink() or not f.is_file():
                continue
            if time.time()-f.stat().st_mtime>TASK_TTL:
                f.unlink(missing_ok=True)
                continue
            tag=json.loads(f.read_text())['tag']
            if TAG_RX.fullmatch(tag):
                active.add(tag)
        except FileNotFoundError:
            continue
    return active

def task_path(key,phase):
    if not re.fullmatch(r'[a-f0-9]{32}',key) or phase not in ('pending','choice','busy'):
        raise ValueError()
    return private_area(TASKS)/(key+'.'+phase)

def stage_batch(tag,link,count):
    if not TAG_RX.fullmatch(tag) or not POST_RX.fullmatch(link):
        raise ValueError()
    active=active_tags()
    identity,files=snapshot()
    names=[s for s in files if s.startswith(tag)]
    if len(names)!=count or not names or not all(FILE_RX.fullmatch(n) for n in names):
        raise ValueError()
    # Freeze the set before passing control to Photos. Never scan for new
    # deletion targets later, even when the user has enabled automatic cleanup.
    safe={n:sig for n,sig in files.items() if n[:37] not in active}
    item={'version':2,'tag':tag,'app':return_app_id(link),'created':time.time(),'root':identity,
          'saved':names,'files':safe}
    key=tag[4:-1]
    with task_path(key,'pending').open('x',encoding='utf8') as stream:
        json.dump(item,stream,ensure_ascii=True,separators=(',',':'))

def take_task(key,phase):
    path=task_path(key,phase)
    if path.is_symlink() or not path.is_file():
        raise ValueError()
    # A one-use record prevents the same callback or permission prompt being replayed.
    busy=task_path(uuid4().hex,'busy')
    path.rename(busy)
    try:
        item=json.loads(busy.read_text())
        # A handoff begun just before an update may still be in the 7.8/7.9
        # format. Convert that private record without opening its old link.
        if item.get('version')==1:
            item['app']=return_app_id(item.pop('post'))
            item['version']=2
        if not (item['version']==2 and 0<=time.time()-item['created']<TASK_TTL and
                TAG_RX.fullmatch(item['tag']) and item['app'] in RETURN_APPS):
            raise ValueError()
        if phase=='pending' and key!=item['tag'][4:-1]:
            raise ValueError()
        if phase=='choice' and item.get('approved_assets') is not True:
            raise ValueError()
        return item,busy
    except Exception:
        busy.unlink(missing_ok=True)
        raise

def valid_receipt(item,lines):
    expected=item['saved']
    if len(lines)!=len(expected) or not expected:
        return False
    by_stem={Path(n).stem:n for n in expected}
    if len(expected)!=len(by_stem):
        return False
    found=[]
    for s in lines:
        s=s.strip()
        resolved=by_stem.get(s,s)
        if resolved not in expected or not resolved.startswith(item['tag']) or not FILE_RX.fullmatch(resolved):
            return False
        found.append(resolved)
    return sorted(found)==sorted(expected)

def verify_current(item):
    if item['root']!=folder_id():
        raise PermissionError()
    for name in item['saved']:
        if not (name.startswith(item['tag']) and FILE_RX.fullmatch(name)):
            raise ValueError()
        current=signature((ROOT/name).lstat())
        if current is None or current!=item['files'][name]:
            raise ValueError()

# Never launch an SNS URL after a save. The receiver's three Open App
# actions are fixed at signing time and cannot be selected by arbitrary URL.
RETURN_APPS={'IG':'Instagram','YT':'YouTube','X':'X'}
RETURN_HOSTS={'www.instagram.com':'IG','www.youtube.com':'YT','x.com':'X'}

def return_app_id(link):
    if not isinstance(link,str) or not POST_RX.fullmatch(link):
        raise ValueError()
    return RETURN_HOSTS[up.urlsplit(link).hostname]

def resume_app(app):
    if not isinstance(app,str) or app not in RETURN_APPS:
        return 1
    # The only URL used at this stage is a local Shortcuts handoff. No post,
    # app scheme, filename or media data is passed to the target social app.
    query=up.urlencode({'name':LEGACY_NAME,'input':'text','text':'APP_'+app})
    print('MS-RETURN ·',RETURN_APPS[app],'앱으로 전환',flush=True)
    try:
        result=os.system('open "shortcuts://run-shortcut?'+query+'"')
    except (OSError,AttributeError,NotImplementedError):
        result=1
    if result:
        print('MS-OPEN · MediaSave7 연결을 확인하세요. 앱 전환기에서 직접 돌아갈 수 있습니다.')
    return int(result!=0)

def clean_snapshot(item):
    if item.get('approved_assets') is not True:
        raise PermissionError()
    verify_current(item)
    deleted=skipped=0
    # Use a directory descriptor when supported. Never follow symlinks, descend
    # into subfolders or accept paths from an invocation of the shortcut.
    dir_ops=getattr(os,'supports_dir_fd',())
    supports=(os.stat in dir_ops and os.unlink in dir_ops and
              os.stat in getattr(os,'supports_follow_symlinks',()) and hasattr(os,'O_NOFOLLOW') and
              hasattr(os,'O_DIRECTORY'))
    fd=None
    if supports:
        try:
            fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        except (NotImplementedError,OSError):
            fd=None
    try:
        if fd is not None:
            st=os.fstat(fd)
            if [st.st_dev,st.st_ino]!=item['root']:
                raise PermissionError()
        active=active_tags()-{item['tag']}
        for filename,original in item['files'].items():
            if (not filename or filename in ('.','..') or '/' in filename or '\x00' in filename
                    or filename[:37] in active):
                skipped+=1
                continue
            try:
                if item['root']!=folder_id():
                    raise PermissionError()
                if fd is not None:
                    s=os.stat(filename,dir_fd=fd,follow_symlinks=False)
                else:
                    s=(ROOT/filename).lstat()
                if not stat.S_ISREG(s.st_mode) or signature(s)!=original:
                    skipped+=1
                    continue
                if fd is not None:
                    os.unlink(filename,dir_fd=fd)
                else:
                    (ROOT/filename).unlink()
                deleted+=1
            except FileNotFoundError:
                pass
            except OSError:
                skipped+=1
        print('MS-CLEAN ·',deleted,'개 삭제 ·',skipped,'개 유지',flush=True)
    finally:
        if fd is not None:
            os.close(fd)

def after_save(data):
    if len(data)>64000:
        raise ValueError()
    parts=base64.b64decode(data,validate=True).decode('utf-8-sig').splitlines()
    if not parts or not TAG_RX.fullmatch(parts[0].strip()):
        raise ValueError()
    tag=parts[0].strip()
    item,busy=take_task(tag[4:-1],'pending')
    try:
        lines=[s.strip() for s in parts[1:] if s.strip()]
        if not valid_receipt(item,lines):
            print('MS-INCOMPLETE · 전체 파일의 사진 저장을 확인하지 못해 파일을 보관합니다.')
        else:
            verify_current(item)
            print(status_text('사진 앱 저장 완료'), f"· {len(item['saved'])}개", flush=True)
            item['approved_assets']=True
            if cleanup_enabled():
                clean_snapshot(item)
            else:
                # A separate short-lived key is generated only after every item
                # has been acknowledged by the Photos step.
                key=uuid4().hex
                p=task_path(key,'choice')
                with p.open('x',encoding='utf8') as f:
                    json.dump(item,f,ensure_ascii=True,separators=(',',':'))
                params={'mode':'clean','id':key,'total':str(len(item['files'])),'saved':str(len(item['saved']))}
                print('MS-ASK · 전체 파일 삭제 여부를 선택하세요.',flush=True)
                if not open_scriptable(params):
                    return 0
                p.unlink(missing_ok=True)
    except Exception:
        print('MS-SKIP · 파일 또는 폴더가 바뀌었거나 정리할 수 없어 남은 파일을 유지합니다.')
    finally:
        busy.unlink(missing_ok=True)
    return resume_app(item['app'])

def apply_choice(key,choice):
    if choice not in ('once','always','keep'):
        raise ValueError()
    item,busy=take_task(key,'choice')
    try:
        if choice=='keep':
            print('MS-KEEP · 이번에는 파일을 지우지 않았습니다.')
        else:
            verify_current(item)
            if choice=='always':
                remember_cleanup(item['root'])
            clean_snapshot(item)
    except Exception:
        print('MS-SKIP · 폴더 또는 파일이 변경됐거나 정리할 수 없어 남은 파일을 유지합니다.')
    finally:
        busy.unlink(missing_ok=True)
    return resume_app(item['app'])


def to_photos(name,tag,link,count):
    # Encode the name once in UTF-8. A space must become %20, never a plus sign.
    name=shortcut_name(name)
    try:
        stage_batch(tag,link,count)
    except Exception:
        print('MS-PREP · 작업 정보를 안전하게 기록할 수 없어 전체 삭제를 사용하지 않습니다.',flush=True)
        # Keep the legacy receipt path if the manifest cannot be created.
        # Never send an unregistered task for disposal.
        if not TAG_RX.fullmatch(tag) or not POST_RX.fullmatch(link):
            return 1
        older='MS7_'+tag[4:]
        batch=[f for f in ROOT.iterdir() if f.name.startswith(tag) and FILE_RX.fullmatch(f.name)]
        if len(batch)!=count or ROOT.is_symlink() or any(p.is_symlink() for p in batch):
            return 1
        for p in batch:
            p.rename(p.with_name(older+p.name[len(tag):]))
        tag=older
    # Pass a short fixed service code, never the original address. The
    # MS7-only fallback can use this code after saving without any cleanup.
    app=return_app_id(link)
    query=up.urlencode({'name':name,'input':'text','text':tag+' '+app},quote_via=up.quote)
    print(f'사진 앱으로 전달 중… {count}개',flush=True)
    result=os.system('open "shortcuts://run-shortcut?'+query+'"')
    if result:
        print('MediaSave7을 열 수 없습니다. 단축어 이름을 확인하세요. 파일은 MediaSave에 남겼습니다.')
    return int(result!=0)

def share(bundle):
    # The first line is generated by a separate Text action in Shortcuts.
    # All shared input, including captions and embedded line breaks, follows it.
    try:
        text=base64.b64decode(bundle,validate=True).decode('utf-8-sig')
        name,separator,shared=text.partition('\n')
        # MediaSave7 is the receiver. Its name is independent of the share sheet title.
        name=LEGACY_NAME
        if not separator or not shared.strip():
            raise ValueError()
    except (ValueError,UnicodeError):
        print('공유 입력을 읽지 못했습니다. 단축어의 첫 번째 텍스트와 공유한 링크를 확인하세요.')
        return 1
    try:
        site,key,link=parse(shared)
    except ValueError:
        print('X 게시물, Instagram 릴스·게시물 또는 YouTube 쇼츠 링크를 공유해 주세요.')
        return 1
    files=run(shared,name)
    tag='MS8_'+uuid4().hex+'_'
    for i,path in enumerate(files,1):
        path.rename(path.with_name(tag+str(i).zfill(3)+path.suffix))
    return to_photos(name,tag,link,len(files))


def _run(text,callback_name=LEGACY_NAME):
    site,key,url=parse(text)
    web_first=site in ('IG','IGshare') and WEB_FLAG.is_file()
    jar=None if web_first else session('IG' if site=='IGshare' else site)
    if site=='IGshare':
        opener=ur.build_opener(Trusted(),ur.HTTPCookieProcessor(jar)) if jar else None
        with (opener.open(ur.Request(url,headers={'User-Agent':UA}),timeout=30) if jar else fetch(url)) as r:
            site,key,url=parse(r.geturl())
        if site!='IG': raise ValueError('릴스 원본 링크를 공유해 주세요.')
    if web_first:
        print('IG-WEB · 웹에서 먼저 확인하도록 설정되어 있습니다.',flush=True)
        return ig_web(key,url,callback_name)
    print(site, '세션 사용' if jar else '비로그인', '· 미디어 확인 중…',flush=True)
    ROOT.mkdir(parents=True,exist_ok=True)
    prefix=datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+site+'-'+('media' if jar else key)+'-'+uuid4().hex[:6]
    saved=[]
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        rows=[]
        if site=='X':
            rows=x_media(key,jar)
        elif site=='IG':
            if jar:
                try:
                    rows=ig_account(key,jar)
                except Exception as exc:
                    if throttled(exc): raise SlowDown() from None
            else:
                rows=ig_media(key,url)
            if '/reel/' in url and not any(row[0]=='video' for row in rows):
                rows=[]
        expected = len(rows)
        referer = ('https://x.com/' if site=='X' else IG) if jar else url
        for index,row in enumerate(rows,1):
            tmp=folder/'item'
            try:
                ext=download(row,tmp,referer,index,expected)
                path=ROOT/(prefix+'-%02d'%index+ext)
                shutil.move(str(tmp),path)
                saved.append(path)
            except Exception as exc:
                if site=='IG' and throttled(exc): raise SlowDown() from None
                if site=='IG' and reason(exc) in LOCAL: raise
                print(index,'번째 파일 저장 실패',type(exc).__name__)
        if not saved:
            try:
                clips=videos(url,folder,site,jar)
            except Exception as exc:
                if throttled(exc): raise SlowDown() from None
                if site=='IG':
                    from yt_dlp.utils import DownloadError
                    code=reason(exc)
                    if code in LOCAL:
                        raise
                    if isinstance(exc,DownloadError) or code in ('AUTH','EMPTY','FORMAT','HTTP'):
                        print('IG-'+code+' · '+MESSAGES[code],flush=True)
                        return ig_web(key,url,callback_name)
                raise
            for i,path in enumerate(clips,1):
                ext=suffix(path,'video')
                dest=ROOT/(prefix+'-%02d'%i+ext)
                shutil.move(str(path),dest)
                saved.append(dest)
    if not saved and site=='IG':
        return ig_web(key,url,callback_name)
    if not saved:
        raise RuntimeError('저장할 수 있는 미디어가 없습니다.')
    report_downloads(len(saved), expected)
    return saved

MESSAGES={
    'SPACE':'iPhone 저장 공간이 부족합니다.',
    'DISK':'파일을 쓸 수 없습니다. a-Shell 폴더 권한을 확인하세요.',
    'NET':'연결이 끊겼거나 시간이 초과됐습니다. 네트워크를 확인하세요.',
    'TLS':'보안 연결 실패입니다. 기기 날짜와 네트워크를 확인하세요.',
    'AUTH':'로그인 또는 게시물 접근 확인이 필요할 수 있습니다.',
    'EMPTY':'게시물의 미디어 정보를 받지 못했습니다.',
    'FORMAT':'저장 가능한 미디어 형식이 확인되지 않았습니다.',
    'HTTP':'서버에서 파일 요청을 처리하지 못했습니다.',
    'EXTRACT':'yt-dlp가 게시물을 처리하지 못했습니다. 정확한 이유는 확인되지 않았습니다.',
    'LIMIT':'요청이 일시적으로 제한되었습니다. 반복 실행을 멈추고 나중에 다시 시도하세요.',
}
LOCAL={'SPACE','DISK','NET','TLS'}

def limited_message(msg):
    return any(word in msg for word in ('http error 429','too many requests','rate-limit','rate limit',
        'please wait a few minutes','try again later','feedback_required','요청이 너무 많'))

def http_limit(ex):
    if throttled(ex):
        return True
    if ex.code in (400,401,403):
        try:
            return limited_message(ex.read(4096).decode('utf-8','ignore').lower())
        except Exception:
            pass
    return False

def causes(exc):
    pending=[exc]
    seen=set()
    while pending and len(seen)<20:
        e=pending.pop()
        if not isinstance(e,BaseException) or id(e) in seen:
            continue
        seen.add(id(e))
        yield e
        pending.extend(getattr(e,k,None) for k in ('__cause__','__context__','cause','reason'))
        info=getattr(e,'exc_info',None)
        if isinstance(info,tuple) and len(info)>1:
            pending.append(info[1])

def reason(exc):
    chain=list(causes(exc))
    # Never log error strings: they may include private URLs or session data.
    msg=' '.join(str(e).lower() for e in chain)
    codes={str(getattr(e,key,'')) for e in chain for key in ('code','status','status_code')}
    errno={getattr(e,'errno',None) for e in chain}
    if '429' in codes or limited_message(msg) or any(isinstance(e,SlowDown) for e in chain):return 'LIMIT'
    if 28 in errno or 'no space left' in msg or 'disk full' in msg:return 'SPACE'
    if errno.intersection({13,30}) or 'permission denied' in msg or 'read-only file system' in msg:return 'DISK'
    if any(w in msg for w in ('certificate_verify_failed','certificate verify failed','ssl:','tls handshake')):return 'TLS'
    if any(isinstance(e,TimeoutError) for e in chain) or any(w in msg for w in ('timed out','timeout','network is unreachable','network connection was lost','failed to resolve','name or service not known','nodename nor servname','connection refused','connection reset','not connected to the internet')):return 'NET'
    if '파일 형식이 올바르지 않습니다.' in msg or '미완료' in msg:return 'FORMAT'
    if 'empty media response' in msg:return 'EMPTY'
    if codes.intersection({'401','403'}) or any(w in msg for w in ('log in','login','sign in','http error 401','http error 403','private post','registered users')):return 'AUTH'
    if any(w in msg for w in ('no video','no formats','format is not available','not a video','no media')):return 'FORMAT'
    if any(re.fullmatch(r'[45][0-9]{2}',c) for c in codes) or 'http error' in msg:return 'HTTP'
    return 'EXTRACT'

def throttled(exc):
    return reason(exc)=='LIMIT'

# The browser helper has no folder access. Accept only a recent, locally started
# job and download the media from its HTTPS CDN, without any account cookies.
BRIDGE = Path.home() / 'Library' / 'Caches' / 'MediaSaveIG78'

def pending(key,kind,callback_name=LEGACY_NAME):
    BRIDGE.mkdir(mode=0o700,parents=True,exist_ok=True)
    if BRIDGE.is_symlink():
        raise ValueError()
    for old in BRIDGE.glob('*.job'):
        if re.fullmatch('[a-f0-9]{32}[.]job',old.name) and not old.is_symlink() and old.is_file() and time.time()-old.stat().st_mtime>900:
            old.unlink(missing_ok=True)
    job=uuid4().hex
    with (BRIDGE/(job+'.job')).open('x') as f:
        json.dump([key,kind,shortcut_name(callback_name)],f,ensure_ascii=True)
    return job

def receive(data):
    if not re.fullmatch('[a-zA-Z0-9_-]{1,96000}',data):raise ValueError()
    payload=json.loads(base64.urlsafe_b64decode(data+'='*(-len(data)%4)))
    job=payload['job']
    if not re.fullmatch('[a-f0-9]{32}',job):raise ValueError()
    path=BRIDGE/(job+'.job')
    if BRIDGE.is_symlink() or path.is_symlink() or not path.is_file() or not 0<=time.time()-path.stat().st_mtime<900:
        print('IG-JOB · 요청이 만료되었거나 이미 처리됐습니다. 게시물을 다시 공유하세요.')
        return 1
    request=json.loads(path.read_text())
    if not isinstance(request,list) or len(request) not in (2,3): raise ValueError()
    key,kind=request[:2]
    callback_name=shortcut_name(request[2]) if len(request)==3 else LEGACY_NAME
    if [key,kind]!=[payload['code'],payload['kind']]: raise ValueError()
    rows=payload['items']
    if not isinstance(rows,list) or not 1<=len(rows)<=20:raise ValueError()
    for media,link in rows:
        if media not in ('image','video') or (kind!='p' and media!='video'):raise ValueError()
        check(link)
        if not re.fullmatch(r'https://(?:[A-Za-z0-9-]+[.])+(?:cdninstagram[.]com|fbcdn[.]net|instagram[.]com)/[^\s\\]+',link,re.I):raise ValueError()
    path.unlink()
    if ROOT.is_symlink(): raise PermissionError('permission denied')
    ROOT.mkdir(parents=True,exist_ok=True)
    tag='MS8_'+uuid4().hex+'_'
    n=0
    print('IG-SAVE · a-Shell에서',len(rows),'개 내려받는 중…',flush=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as td:
        tmp=Path(td)/'part'
        for i,(media,link) in enumerate(rows,1):
            try:
                ext=download((media,link,None),tmp,IG,i,len(rows))
                tmp.rename(ROOT/(tag+str(i).zfill(3)+ext))
                n+=1
            except Exception as e:
                error=reason(e)
                print('IG-'+error,'·',i,'번째 파일 ·',MESSAGES[error])
                if error in LOCAL or error=='LIMIT':break
    if not n:
        print('IG-STOP · 새로 저장된 파일이 없어 사진 앱으로 전달하지 않았습니다.')
        return 1
    report_downloads(n, len(rows))
    link=IG+kind+'/'+key+'/'
    return to_photos(callback_name,tag,link,n)

def folder_test():
    if ROOT.is_symlink():raise PermissionError('permission denied')
    ROOT.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=ROOT,prefix='.probe74-') as f:
        f.write(b'MediaSave74')
        f.seek(0)
        if f.read()!=b'MediaSave74':raise IOError()
    job=pending('Probe','reel')
    (BRIDGE/(job+'.job')).unlink()
    folder_id()
    private_area(TASKS)
    installation_id()
    print('IG-OK 8.1 · a-Shell 연결과 폴더 읽기·쓰기 정상',flush=True)
    print('MediaSave 전체 파일 삭제 ·','항상 허용' if cleanup_enabled() else '매번 묻기',flush=True)

def open_scriptable(params):
    target='scriptable:///run/MediaSaveIG78?'+up.urlencode(params)
    status=os.system('open "'+target+'"')
    if status!=0:
        print('IG-OPEN · Scriptable의 MediaSaveIG78 설치와 이름을 확인하세요.')
    return status

def ig_web(key,url,callback_name=LEGACY_NAME):
    # Hand off only a post identifier, its type, and a one-time job ID.
    if not re.fullmatch(r'[A-Za-z0-9_-]{3,56}',key):
        raise ValueError()
    kind='reel' if '/reel/' in url else ('tv' if '/tv/' in url else 'p')
    try:
        job=pending(key,kind,callback_name)
    except Exception as exc:
        msg='저장 공간이 부족합니다.' if reason(exc)=='SPACE' else 'a-Shell에 작업 정보를 기록하지 못했습니다.'
        print('IG-JOB-CREATE ·',msg)
        raise SystemExit(1) from None
    print('IG-OPEN · Scriptable에서 MediaSaveIG78를 엽니다. 제한 안내가 보이면 중단하세요.',flush=True)
    result=open_scriptable({'code':key,'kind':kind,'job':job,'install':installation_id()})
    if result!=0:
        raise SystemExit(1)
    # Continue only when the web helper returns with this pending job.
    raise SystemExit(0)

def run(text,callback_name=LEGACY_NAME):
    try:
        return _run(text,callback_name)
    except SlowDown:
        print('LIMIT ·',MESSAGES['LIMIT'])
    except YouTubeError as exc:
        print(exc)
    except SessionError as exc:
        print('세션 확인 필요 ·',exc)
    except ImportError:
        print('a-Shell에서 pip install -U yt-dlp 를 실행하세요.')
    except Exception as exc:
        code=reason(exc)
        print('저장 실패 ·',code,'·',MESSAGES[code])
    raise SystemExit(1)

def main():
    if len(sys.argv)>1 and sys.argv[1] in ('--finish','--clean','--cleanup-ask'):
        try:
            if len(sys.argv)==3 and sys.argv[1]=='--finish':
                raise SystemExit(after_save(sys.argv[2]))
            if len(sys.argv)==4 and sys.argv[1]=='--clean':
                raise SystemExit(apply_choice(sys.argv[2],sys.argv[3]))
            if len(sys.argv)==2 and sys.argv[1]=='--cleanup-ask':
                ask_cleanup_again()
                return
            raise ValueError()
        except Exception:
            print('MS-CHECK · 요청이 만료되었거나 이미 처리됐습니다. 정리를 중단했습니다.')
            raise SystemExit(1) from None
    if len(sys.argv)==3 and sys.argv[1]=='--return-test':
        code=sys.argv[2].strip().upper()
        if code not in RETURN_APPS:
            print('사용법  python3 ~/Documents/MediaSave.py --return-test IG 또는 YT 또는 X')
            raise SystemExit(1)
        raise SystemExit(resume_app(code))
    if len(sys.argv)==3 and sys.argv[1]=='--share':
        raise SystemExit(share(sys.argv[2]))
    if len(sys.argv)==3 and sys.argv[1]=='--ig-receive':
        try:
            raise SystemExit(receive(sys.argv[2]))
        except Exception as exc:
            code=reason(exc)
            msg=MESSAGES[code] if code in LOCAL else '미디어 전달 정보를 확인할 수 없습니다. 게시물을 다시 공유하세요.'
            print('IG-RECEIVE ·',msg)
            raise SystemExit(1) from None
    if len(sys.argv)!=2:
        raise ValueError('단축어의 Base64 줄바꿈을 없음으로 설정하세요.')
    arg=sys.argv[1]
    if arg in ('--ig-web','--ig-auto'):
        if WEB_FLAG.is_symlink():
            raise SessionError('설정 경로를 확인하세요.')
        if arg=='--ig-web':
            if not WEB_FLAG.exists():
                WEB_FLAG.touch(mode=0o600,exist_ok=False)
            print('Instagram은 Scriptable에서 먼저 엽니다. 원래 방식으로 복구하려면 --ig-auto를 사용하세요.')
        else:
            WEB_FLAG.unlink(missing_ok=True)
            print('Instagram 자동 다운로드 우선 모드를 복구했습니다.')
        return
    if arg=='--ig-folder-test':
        try:
            folder_test()
        except Exception as exc:
            code=reason(exc)
            msg=MESSAGES[code] if code in ('DISK','SPACE') else 'a-Shell의 MediaSave 폴더 또는 작업 파일을 만들지 못했습니다.'
            print('IG-FOLDER ·',msg)
            raise SystemExit(1) from None
        return
    if arg=='--ig-test':
        print('MediaSave 8.1 · 1/2 · Scriptable로 이동합니다.',flush=True)
        print('Scriptable 연결 확인 · 계정이나 게시물에 접근하지 않습니다.',flush=True)
        if open_scriptable({'check':'1'}):
            raise SystemExit(1)
        return
    if arg=='--sessions':
        status()
        return
    if arg=='--yt-last':
        print('최근 YouTube MP4 ·',yt_quality() or '아직 기록이 없습니다.')
        return
    if arg=='--check':
        import yt_dlp.version
        from yt_dlp import YoutubeDL
        with YoutubeDL(opts()):
            pass
        ROOT.mkdir(parents=True,exist_ok=True)
        print(status_text('MediaSave 8.1 준비 완료'), '· yt-dlp', yt_dlp.version.__version__, ROOT)
        print('저장 후 복귀 · MediaSave7 앱 열기 · Instagram, YouTube, X')
        print('다운로드 진행률 표시 · YouTube 최고 해상도 우선')
        previous=yt_quality()
        if previous:
            print('최근 YouTube MP4 ·',previous)
        print('Instagram ·','웹 우선' if WEB_FLAG.is_file() else '자동 다운로드 우선')
        print('MediaSave 전체 파일 삭제 ·','항상 허용' if cleanup_enabled() else '매번 묻기')
        status()
        return
    text=arg if arg.startswith('https://') else base64.b64decode(arg,validate=True).decode('utf8')
    files=run(text)
    print('저장 위치 · 나의 iPhone → a-Shell → MediaSave',flush=True)
    if len(files)==1 and (sys.platform=='ios' or os.getenv('SHORTCUTS') or '/Containers/Data/Application/' in str(ROOT)):
        try:
            os.system('open '+shlex.quote(str(files[0])))
        except (OSError,AttributeError,NotImplementedError):
            pass
    elif len(files)>1:
        print('사진 앱으로 옮기려면 파일 앱에서 저장한 항목을 선택하고 공유 → 저장을 누르세요.')

if __name__=='__main__':
    try:
        main()
    except ImportError:
        print('a-Shell에서 pip install -U yt-dlp 를 실행하세요.')
        sys.exit(1)
    except SessionError as e:
        print('세션 확인 필요 ·',e)
        sys.exit(1)
    except Exception:
        print('저장 실패 · 링크, 계정의 열람 권한, 세션 만료, 네트워크 및 yt-dlp 업데이트를 확인하세요.')
        sys.exit(1)
