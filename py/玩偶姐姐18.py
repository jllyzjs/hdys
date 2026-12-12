# 玩偶姐姐 FongMi 爬虫 v1.0.0（Rocky，2026-12-09）
#‍​​‌‌​​​‌​​‌‌​‌‌​​​‌‌‌​​​​​‌‌‌​​‌​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌​​​​‌‌‌​​‌​​‌‌‌​​‌​​‌‌‌​​​‍
import re
import json
import gzip
import zlib
import hashlib
import urllib.parse

from lxml import etree

TIMEOUT_MS = 8000
PAGE_SIZE = 36
DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

CATS = [
    ("latest", "最新", "/latest/"),
    ("madou", "麻豆传媒映画", "/麻豆传媒映画/"),
    ("91zp", "91制片厂", "/91制片厂/"),
    ("tianmei", "天美传媒", "/天美传媒/"),
    ("69films", "69FILMS", "/69FILMS/"),
    ("mitao", "蜜桃影像传媒", "/蜜桃影像传媒/"),
    ("huangjia", "皇家华人", "/皇家华人/"),
    ("xingkong", "星空无限传媒", "/星空无限传媒/"),
    ("jingdong", "精东影业", "/精东影业/"),
    ("lebo", "乐播传媒", "/乐播传媒/"),
    ("chengren", "成人头条", "/成人头条/"),
    ("wuya", "乌鸦传媒", "/乌鸦传媒/"),
    ("tuzi", "兔子先生", "/兔子先生/"),
    ("xingba", "杏吧原创", "/杏吧原创/"),
    ("mini", "mini传媒", "/mini传媒/"),
    ("daxiang", "大象传媒", "/大象传媒/"),
    ("kaixin", "开心鬼传媒", "/开心鬼传媒/"),
    ("psycho", "PsychoPorn", "/PsychoPorn/"),
    ("tangxin", "糖心Vlog", "/糖心Vlog/"),
    ("aidou", "爱豆传媒", "/爱豆传媒/"),
    ("xingshijie", "性视界传媒", "/性视界传媒/"),
    ("caomei", "草霉视频", "/草霉视频/"),
    ("guodong", "果冻传媒", "/果冻传媒/"),
    ("maozhua", "猫爪影像", "/猫爪影像/"),
#‍​​‌‌​​​‌​​‌‌​‌‌​​​‌‌‌​​​​​‌‌‌​​‌​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌​​​​‌‌‌​​‌​​‌‌‌​​‌​​‌‌‌​​​‍
    ("luoli", "萝莉社", "/萝莉社/"),
    ("sa", "SA国际传媒", "/SA国际传媒/"),
    ("xiangjiao", "香蕉视频", "/香蕉视频/"),
    ("weimi", "微密圈", "/微密圈/"),
    ("hulu", "葫芦影业", "/葫芦影业/"),
    ("mengliao", "猛料原创", "/猛料原创/"),
    ("tianmeiyingshi", "天美影视", "/天美影视/"),
    ("91qiezi", "91茄子", "/91茄子/"),
    ("wutuobang", "乌托邦传媒", "/乌托邦传媒/"),
    ("weinasi", "维纳斯", "/维纳斯/"),
    ("flicko", "FLICKO", "/FLICKO/"),
    ("hunter", "Pussy Hunter", "/Pussy Hunter/"),
    ("guanxi", "冠希传媒", "/冠希传媒/"),
]

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://hongkongdollvideo.com"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = DESKTOP_UA
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                self.options = json.loads(extend)
            except Exception:
                self.options = {}
        host = str(self.options.get("host") or "").strip().rstrip("/")
        if host.startswith("http://") or host.startswith("https://"):
            self.siteUrl = host
        return None

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(
            k in low
            for k in (".m3u8", ".mp4", ".flv", ".mkv", ".avi", ".ts", ".mpd")
        )

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _headers(self, referer=""):
        return {
            "User-Agent": self._ua,
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,"
                "image/avif,image/webp,*/*;q=0.8"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Connection": "keep-alive",
        }

    def _fetch(self, target_url, referer=""):
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url
        options = {
            "headers": self._headers(referer),
            "timeout": TIMEOUT_MS,
            "buffer": 3,
        }
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, options)
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err}
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                return {"code": -1, "text": "", "bytes": b"", "err": last_err}
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
#‍​​‌‌​​​‌​​‌‌​‌‌​​​‌‌‌​​​​​‌‌‌​​‌​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌​​​​‌‌‌​​‌​​‌‌‌​​‌​​‌‌‌​​​‍
                raw = raw.encode("utf-8")
            if code in (451, 403, 429) and attempt == 0:
                continue
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                enc = headers_out.get("Content-Encoding", "") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        pass
            try:
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("latin1", errors="ignore")
            err = "" if 200 <= code < 300 else "HTTP %s" % code
            return {"code": code, "text": text, "bytes": raw, "err": err}
        return {"code": -1, "text": "", "bytes": b"", "err": last_err}

    def _full_url(self, url):
        s = str(url or "").strip()
        if not s:
            return ""
        if s.startswith("//"):
            return "https:" + s
        if s.startswith("http://") or s.startswith("https://"):
            return s
        return urllib.parse.urljoin(self.siteUrl + "/", s)

    def _pic_url(self, poster):
        if not poster:
            return ""
        try:
            return self.proxyUrl({"type": "img", "url": poster})
        except Exception:
            return poster

    def _cat_path(self, tid):
        for cid, _name, path in CATS:
            if cid == tid:
                return path
        return CATS[0][2]

    def _encode_path(self, path):
        return "/".join(
            urllib.parse.quote(seg) for seg in str(path).split("/")
        )

    def _active_page(self, html_text):
        m = re.search(
            r'page-item active"><a class="page-link">(\d+)', html_text or ""
        )
        return int(m.group(1)) if m else 0

    def _parse_cards(self, html_text):
        root = etree.HTML(html_text or "")
        items = []
        if root is None:
            return items
        for node in root.xpath("//*[contains(@class,'video-item')]"):
            anchors = node.xpath(".//*[contains(@class,'thumb')]//a")
            if not anchors:
                continue
            anchor = anchors[0]
            href = anchor.get("href") or ""
            m = re.search(r"/video/([0-9a-f]+)\.html", href)
            if not m:
                continue
            title = (anchor.get("title") or "").strip()
            if not title:
                titles = node.xpath(".//*[contains(@class,'video-title')]")
                if titles:
                    title = "".join(titles[0].itertext()).strip()
            if not title:
                continue
            cover = ""
            imgs = node.xpath(".//*[contains(@class,'thumb')]//img")
            if imgs:
                cover = imgs[0].get("data-src") or imgs[0].get("src") or ""
                if cover.startswith("data:"):
                    cover = ""
            if cover:
                cover = self._full_url(cover)
            badge = ""
            durs = node.xpath(".//*[contains(@class,'duration')]")
            if durs:
                badge = "".join(durs[0].itertext()).strip()[:24]
            items.append(
                {
                    "vod_id": m.group(1),
                    "vod_name": title,
                    "vod_pic": self._pic_url(cover),
                    "vod_remarks": format_remarks("蝴蝶影视", badge),
                    "style": {"type": "rect", "ratio": 1.78},
                }
            )
        return items

    def _page_result(self, items, page):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
#‍​​‌‌​​​‌​​‌‌​‌‌​​​‌‌‌​​​​​‌‌‌​​‌​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌​​​​‌‌‌​​‌​​‌‌‌​​‌​​‌‌‌​​​‍
                "total": 0,
            }
        full = len(items) >= PAGE_SIZE
        pagecount = page + 1 if full else page
        total = pagecount * PAGE_SIZE if full else (page - 1) * PAGE_SIZE + len(items)
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def _fetch_list(self, url, page):
        res = self._fetch(url)
        code = res.get("code", 0)
        if code == 404:
            return []
        if code == -1:
            raise RuntimeError("列表请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= code < 300:
            raise RuntimeError("列表暂时不可用（HTTP %s）" % code)
        text = res.get("text", "")
        act = self._active_page(text)
        if page > 1 and act > 0 and act < page:
            return []
        return self._parse_cards(text)

    def homeContent(self, filter):
        return {
            "class": [
                {"type_id": cid, "type_name": name} for cid, name, _p in CATS
            ]
        }

    def homeVideoContent(self):
        url = self.siteUrl + self._encode_path(self._cat_path("latest"))
        return {"list": self._fetch_list(url, 1)}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        base = self._encode_path(self._cat_path(str(tid or "latest")))
        url = self.siteUrl + base
        if page > 1:
            url += str(page) + ".html"
        return self._page_result(self._fetch_list(url, page), page)

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_result([], page)
        url = self.siteUrl + "/search/" + urllib.parse.quote(keyword) + "/"
        if page > 1:
            url += str(page) + ".html"
        return self._page_result(self._fetch_list(url, page), page)

    def _brand_block(self):
        rule = ""
        for _i in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            rule,
        ]

    def _summary(self, title, genres, date):
        lines = self._brand_block()
        parts = [title]
        if genres:
            parts.append("、".join(genres))
        if date:
            parts.append("发布：" + date)
        body = " · ".join(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail_page(self, video_id):
        url = self.siteUrl + "/video/" + video_id + ".html"
        res = self._fetch(url)
        status = res.get("code", 0)
        if status == 404:
            raise ValueError("未找到该影片")
        if status == -1:
            raise RuntimeError("详情请求失败：" + str(res.get("err") or "网络错误"))
        if not 200 <= status < 300:
            raise RuntimeError("详情暂时不可用（HTTP %s）" % status)
        return res.get("text", "")

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        if not vid:
            raise ValueError("未找到该影片")
        html_text = self._detail_page(vid)
        root = etree.HTML(html_text or "")
        if root is None:
            raise ValueError("未找到该影片")
        titles = root.xpath("//h1")
        title = "".join(titles[0].itertext()).strip() if titles else ""
        if not title:
            raise ValueError("未找到该影片")
        poster = ""
        og_images = root.xpath("//meta[@property='og:image']/@content")
#‍​​‌‌​​​‌​​‌‌​‌‌​​​‌‌‌​​​​​‌‌‌​​‌​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌​​​​‌‌‌​​‌​​‌‌‌​​‌​​‌‌‌​​​‍
        if og_images:
            poster = self._full_url(og_images[0])
        genres = []
        for node in root.xpath(
            "//*[contains(@class,'video-tags')]//*[contains(@class,'tag')]"
        ):
            tag_text = "".join(node.itertext()).strip()
            if tag_text and tag_text not in genres:
                genres.append(tag_text)
        date = ""
        dates = root.xpath("//*[contains(@class,'date')]")
        if dates:
            date = "".join(dates[0].itertext()).strip()
        year_m = re.search(r"(\d{4})", date)
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": self._pic_url(poster),
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_year": year_m.group(1) if year_m else "",
            "vod_area": "",
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(
                "蝴蝶影视", ("发布 " + date) if date else "正片"
            ),
            "vod_content": self._summary(title, genres, date),
            "vod_play_from": "蝴蝶专线",
            "vod_play_url": "正片$" + vid,
        }
        if genres:
            vod["vod_class"] = "、".join(genres)
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        return {
            "list": [
                item for response in responses for item in response["list"]
            ]
        }

    def _xor_hex(self, hex_text, key):
        key_bytes = key.encode("utf-8")
        out = bytearray()
        for i in range(0, len(hex_text), 2):
            code = int(hex_text[i:i + 2], 16)
            out.append(code ^ key_bytes[(i // 2) % len(key_bytes)])
        return bytes(out).decode("utf-8")

    def _decode_stream(self, html_text):
        m = re.search(r'var __PAGE__PARAMS__="([^"]+)"', html_text or "")
        if not m:
            raise ValueError("未找到页面参数")
        param = m.group(1)
        if len(param) <= 32:
            raise ValueError("播放地址解密失败")
        try:
            page_obj = json.loads(self._xor_hex(param[:-32], param[-32:]))
        except Exception:
            raise ValueError("播放地址解密失败")
        embed_url = ""
        if isinstance(page_obj, dict):
            player = page_obj.get("player") or {}
            if isinstance(player, dict):
                embed_url = str(player.get("embedUrl") or "")
        if not embed_url:
            raise ValueError("未找到播放嵌入地址")
        parts = embed_url.split("?token=")
        if len(parts) < 2 or not parts[1]:
            raise ValueError("播放地址解密失败")
        token = parts[1]
        if len(token) <= 10:
            raise ValueError("播放地址解密失败")
        tail = token[-10:]
        md5_hex = hashlib.md5(tail.encode("utf-8")).hexdigest()
        xor_key = md5_hex[8:24][::-1]
        try:
            stream_obj = json.loads(self._xor_hex(token[:-10], xor_key))
        except Exception:
            raise ValueError("播放地址解密失败")
        stream = ""
        if isinstance(stream_obj, dict):
            stream = str(stream_obj.get("stream") or "")
        if not stream or not re.match(r"https?://", stream):
            raise ValueError("播放地址解密失败")
        return stream

    def playerContent(self, flag, id, vipFlags):
        vid = str(id or "").strip()
        m = re.search(r"/video/([0-9a-f]+)\.html", vid)
        if m:
            vid = m.group(1)
        if not vid:
            return {"parse": 0, "url": "", "msg": "作品编号无效"}
        try:
            html_text = self._detail_page(vid)
        except ValueError as e:
#‍​​‌‌​​​‌​​‌‌​‌‌​​​‌‌‌​​​​​‌‌‌​​‌​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌​​​​‌‌‌​​‌​​‌‌‌​​‌​​‌‌‌​​​‍
            return {"parse": 0, "url": "", "msg": str(e)}
        except Exception as e:
            return {"parse": 0, "url": "", "msg": str(e)}
        try:
            stream = self._decode_stream(html_text)
        except ValueError as e:
            return {"parse": 0, "url": "", "msg": str(e)}
        headers = {
            "User-Agent": DESKTOP_UA,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl,
        }
        result = {"parse": 0, "url": stream, "header": headers}
        if ".m3u8" not in stream.lower():
            result["format"] = "hls"
        return result

    def proxy(self, params):
        ptype = str(params.get("type") or "")
        url = str(params.get("url") or "")
        if ptype != "img" or not url:
            return [404, "text/plain", b"not found"]
        res = self._fetch(url, referer=self.siteUrl + "/")
        raw = res.get("bytes", b"")
        if res.get("code", 0) != 200 or not raw:
            return [502, "text/plain", b"upstream error"]
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"too large"]
        mime = ""
        if raw.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif raw.startswith(b"\x89PNG"):
            mime = "image/png"
        elif raw.startswith(b"GIF8"):
            mime = "image/gif"
        elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            mime = "image/webp"
        if not mime:
            return [502, "text/plain", b"bad image"]
        return [200, mime, raw]

# --- System Signature ---
#‍​​‌‌​​​‌​​‌‌​‌‌​​​‌‌‌​​​​​‌‌‌​​‌​​‌‌​‌​‌​​‌‌​​‌​​​‌‌​‌​​​​‌‌‌​​‌​​‌‌‌​​‌​​‌‌‌​​​‍
# Source: https://sub.lytvs.top/trap?token=tk_1f0f1d66&t=1797030189651&sig=77b99eb42404edde
