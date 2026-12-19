import time
import random
import string
import asyncio
import inspect
from functools import wraps

import httpx

from gsuid_core.subscribe import gs_subscribe


def timed_async_cache(expiration, condition=lambda x: True, key=None):
    def decorator(func):
        cache = {}
        locks = {}

        sig = inspect.signature(func)
        params = list(sig.parameters.keys())
        is_cls_method = params and params[0] in ["self", "cls"]

        def _make_key(args, kwargs):
            if key is not None:
                return key(*args, **kwargs)
            if is_cls_method and args and hasattr(args[0], "__class__"):
                base_key = f"{args[0].__class__.__name__}.{func.__name__}"
                key_args = args[1:]
            else:
                base_key = func.__name__
                key_args = args
            try:
                ck = (base_key, key_args, tuple(sorted(kwargs.items())))
                hash(ck)
            except TypeError:
                ck = (base_key, repr(key_args), repr(sorted(kwargs.items())))
            return ck

        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_time = time.time()
            cache_key = _make_key(args, kwargs)

            if cache_key not in locks:
                locks[cache_key] = asyncio.Lock()

            if cache_key in cache:
                value, timestamp = cache[cache_key]
                if current_time - timestamp < expiration:
                    return value

            async with locks[cache_key]:
                if cache_key in cache:
                    value, timestamp = cache[cache_key]
                    if current_time - timestamp < expiration:
                        return value

                value = await func(*args, **kwargs)
                if condition(value):
                    cache[cache_key] = (value, current_time)

                for stale in [
                    k for k, (_, ts) in cache.items()
                    if k != cache_key and current_time - ts >= expiration
                ]:
                    cache.pop(stale, None)
                    stale_lock = locks.get(stale)
                    if stale_lock is not None and not stale_lock.locked():
                        locks.pop(stale, None)
                return value

        return wrapper

    return decorator


@timed_async_cache(86400)
async def get_public_ip(host="127.127.127.127"):
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get("https://event.kurobbs.com/event/ip", timeout=4)
            ip = r.text
            return ip
    except Exception:
        pass

    # 尝试从 ipify 获取 IP 地址
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get("https://api.ipify.org/?format=json", timeout=4)
            ip = r.json()["ip"]
            return ip
    except Exception:
        pass

    # 尝试从 httpbin.org 获取 IP 地址
    try:
        async with httpx.AsyncClient() as client:
            r = await client.get("https://httpbin.org/ip", timeout=4)
            ip = r.json()["origin"]
            return ip
    except Exception:
        pass

    return host


def generate_random_string(length=32):
    # 定义可能的字符集合
    characters = string.ascii_letters + string.digits + string.punctuation
    # 使用random.choice随机选择字符，并连接成字符串
    random_string = "".join(random.choice(characters) for i in range(length))
    return random_string


async def get_hide_uid_pref(uid: str, user_id: str, bot_id: str, game_id=None) -> str:
    """读 WavesUser.hide_uid_self_value, 没绑定就回空 (走全局 HideUid)。

    渲染入口在自己拿 ck 之外多一次 SELECT, 换来 hide_uid 可以纯按入参决策、
    避免反向查 + cache 多实例不同步的坑。
    """
    from .database.models import WavesUser
    from .constants import WAVES_GAME_ID
    try:
        user = await WavesUser.select_waves_user(uid, user_id, bot_id, game_id=game_id or WAVES_GAME_ID)
        return user.hide_uid_self_value if user else ""
    except Exception:
        return ""


def hide_uid(uid, user_pref: str = "") -> str:
    """
    user_pref: 该 uid 的 WavesUser.hide_uid_self_value, 由调用方从已取到的
        user 行传入。"on" 强制隐藏 / "off" 强制不隐藏 / "" 跟随全局 HideUid。
        没有 user 上下文的调用 (日志/无 ck 渲染等) 不传, 自然走全局配置。
    """
    from ..config import KuroConfig

    uid_str = str(uid) if uid is not None else ""
    if user_pref == "off":
        return uid_str
    if user_pref != "on":
        if not KuroConfig.get_config("HideUid").data:
            return uid_str
    if len(uid_str) < 2:
        return uid_str
    return uid_str[:2] + "*" * 4 + uid_str[-2:]


filter_msg = [
    "角色查询失败",
    "漂泊者绑定角色",
]


# 发送主人信息
async def _send_master_info_impl(msg: str):
    # 过滤
    for i in filter_msg:
        if i in msg:
            return

    subscribes = await gs_subscribe.get_subscribe("联系主人")
    if not subscribes:
        return
    for sub in subscribes:
        await sub.send(f"【联系主人】：{msg}")
    return True


@timed_async_cache(300, lambda x: x)
async def send_master_info(msg: str):
    return await _send_master_info_impl(msg)


# 系统维护提示 cd 单独加长(1小时), 避免维护期间频繁打扰主人
@timed_async_cache(3600, lambda x: x)
async def send_master_info_maintenance(msg: str):
    return await _send_master_info_impl(msg)
