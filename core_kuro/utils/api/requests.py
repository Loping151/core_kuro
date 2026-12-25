import sys
import json
import time
import asyncio
from typing import Any, Dict, List, Tuple, Union, Literal, Mapping, Optional
from urllib.parse import urlsplit

import aiohttp
from gsuid_core.logger import logger
from aiohttp import ClientTimeout, ContentTypeError

from .captcha import get_solver
from .captcha.base import CaptchaResult
from .captcha.errors import CaptchaError
from ..constants import WAVES_GAME_ID
from ..database.models import WavesUser
from ...config import KuroConfig
from .request_util import (
    KURO_VERSION,
    KuroApiResp,
    get_base_header,
)

from .api import (
    MAIN_URL,
    LOGIN_URL,
    SERVER_ID,
    REFRESH_URL,
    BASE_DATA_URL,
    GAME_DATA_URL,
    LOGIN_LOG_URL,
    REQUEST_TOKEN,
    ROLE_LIST_URL,
    SERVER_ID_NET,
    NET_SERVER_ID_MAP,
    FIND_ROLE_LIST_URL,
)

READ_PATHS = ("/aki/", "/haru/", "/gamer/", "/user/login/log", "/user/role/")
PROXY_SESSION_SECONDS = 30


class KuroApi:
    resp_model = KuroApiResp
    ssl_verify = True
    captcha_solver = get_solver()
    if captcha_solver:
        logger.success(f"[鸣潮·API] 使用过码器: {captcha_solver.get_name()}")
    renew_bat = True

    def _proxy(self, caller: str):
        funcs = KuroConfig.get_config("NeedProxyFunc").data or []
        if "all" in funcs or caller in funcs:
            return KuroConfig.get_config("LocalProxyUrl").data or None

    def _url(self, url: str) -> str:
        if url.startswith(MAIN_URL + "/"):
            return (KuroConfig.get_config("KuroUrlProxyUrl").data or MAIN_URL).rstrip("/") + url[len(MAIN_URL) :]
        return url

    _sessions: Dict[Tuple[Optional[str], int], aiohttp.ClientSession] = {}
    _session_lock = asyncio.Lock()

    async def get_session(self, proxy: Optional[str] = None) -> aiohttp.ClientSession:
        slot = int(time.monotonic() // PROXY_SESSION_SECONDS) if proxy else 0
        key = (proxy, slot)

        if key in self._sessions and not self._sessions[key].closed:
            return self._sessions[key]

        async with self._session_lock:
            if key in self._sessions and not self._sessions[key].closed:
                return self._sessions[key]

            session = aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(ssl=self.ssl_verify),
            )

            self._sessions[key] = session
            for old in [k for k in self._sessions if k[0] and k[1] < slot - 4]:
                await self._sessions.pop(old).close()
            return session

    # 与 utils.at_help.is_intl_uid 同一判定 (>=2e8 即国际服),
    # 区别仅在于这里是类方法、那边是模块级函数; 改动需保持两处一致。
    def is_net(self, roleId):
        _temp = int(roleId)
        return _temp >= 200000000

    def get_server_id(self, roleId, serverId: Optional[str] = None):
        if serverId:
            return serverId
        if self.is_net(roleId):
            return NET_SERVER_ID_MAP.get(int(roleId) // 100000000, SERVER_ID_NET)
        return SERVER_ID

    async def refresh_bat_token(self, waves_user: WavesUser):
        success, access_token = await self.get_request_token(waves_user.uid, waves_user.cookie, waves_user.did, game_id=waves_user.game_id)
        if not success:
            return None  # bat refresh 失败, caller 据此区分成功/失败

        waves_user.bat = access_token
        await WavesUser.update_data_by_data(
            select_data={
                "uid": waves_user.uid,
                "game_id": waves_user.game_id,
            },
            update_data={"bat": access_token},
        )
        return waves_user

    async def refresh_bat_by_value(self, bat: str) -> Optional[str]:
        if not bat:
            return None
        waves_user = await WavesUser.select_data_by_bat(bat)
        if not waves_user or not await self.refresh_bat_token(waves_user):
            return None
        return waves_user.bat

    async def get_used_headers(
        self, cookie: str, uid: str, needToken=False, game_id: Optional[int] = WAVES_GAME_ID
    ) -> Dict[str, Any]:
        headers = {
            # "token": cookie,
            "did": "",
            "b-at": "",
        }
        if needToken:
            headers["token"] = cookie
        waves_user: Optional[WavesUser] = await WavesUser.select_data_by_cookie_and_uid(
            cookie=cookie,
            uid=uid,
            game_id=game_id,
        ) or await WavesUser.select_data_by_cookie(
            cookie=cookie,
            game_id=game_id,
        )

        if not waves_user:
            return headers

        headers["did"] = waves_user.did or ""
        headers["b-at"] = waves_user.bat or ""
        return headers

    async def get_self_waves_ck(self, uid: str, user_id: str, bot_id: str) -> Optional[str]:
        # 返回空串 表示绑定已失效
        waves_user = await WavesUser.select_waves_user(uid, user_id, bot_id, game_id=WAVES_GAME_ID)
        if not waves_user or not waves_user.cookie:
            return ""

        # 国际服账号走 launcher SDK auto_token，cookie 不是 kurobbs JWT，
        # 不能跑 login_log，否则会被错误地标记 status="无效"。SDK 链路自行处理凭据。
        # is_login=True 不能用作判别（kurobbs 登录流也会写 is_login=True）。
        if self.is_net(uid):
            return ""

        if waves_user.status == "无效":
            return ""

        data = await self.login_log(uid, waves_user.cookie)
        if not data.success:
            await data.mark_cookie_invalid(uid, waves_user.cookie)
            return ""

        data = await self.refresh_data(uid, waves_user.cookie)
        if not data.success:
            if data.is_server_maintenance:
                logger.warning(f"[鸣潮·API] 官方系统维护中，跳过刷新，UID: {uid}")
                await WavesUser.update_last_used_time(uid, user_id, bot_id, game_id=WAVES_GAME_ID)
                return waves_user.cookie
            if data.is_bat_token_invalid:
                if waves_user := await self.refresh_bat_token(waves_user):
                    # 更新最后使用时间
                    await WavesUser.update_last_used_time(uid, user_id, bot_id, game_id=WAVES_GAME_ID)
                    return waves_user.cookie
            else:
                await data.mark_cookie_invalid(uid, waves_user.cookie)
            return ""

        # 更新最后使用时间
        await WavesUser.update_last_used_time(uid, user_id, bot_id, game_id=WAVES_GAME_ID)
        return waves_user.cookie

    async def get_kuro_role_list(self, token: str, did: str, game_id: Union[int, str] = WAVES_GAME_ID):
        header = await get_base_header()
        header.update(
            {
                "token": token,
                "devCode": did,
            }
        )
        data = {"gameId": game_id}

        return await self._waves_request(ROLE_LIST_URL, "POST", header, data=data)

    async def get_daily_info(self, roleId: str, token: str, gameId: Union[str, int] = WAVES_GAME_ID):
        """每日"""
        header = await get_base_header()
        used_headers = await self.get_used_headers(cookie=token, uid=roleId, needToken=True)
        header.update(used_headers)
        data = {
            "type": "2",
            "sizeType": "1",
            "gameId": gameId,
            "serverId": self.get_server_id(roleId),
            "roleId": roleId,
        }
        return await self._waves_request(
            GAME_DATA_URL,
            "POST",
            header,
            data=data,
        )

    async def refresh_data(self, roleId: str, token: str, serverId: Optional[str] = None):
        """刷新数据"""
        header = await get_base_header()
        used_headers = await self.get_used_headers(cookie=token, uid=roleId)
        header.update(used_headers)
        data = {
            "gameId": WAVES_GAME_ID,
            "serverId": self.get_server_id(roleId, serverId),
            "roleId": roleId,
        }
        return await self._waves_request(REFRESH_URL, "POST", header, data=data, renew_bat=False)

    async def login_log(self, roleId: str, token: str, game_id: int = WAVES_GAME_ID):
        """登录校验"""
        header = await get_base_header()
        used_headers = await self.get_used_headers(cookie=token, uid=roleId, game_id=game_id)
        header.update(
            {
                "token": token,
                "devCode": used_headers.get("did", ""),
                "version": KURO_VERSION,
            }
        )

        data = {}
        return await self._waves_request(LOGIN_LOG_URL, "POST", header, data=data)

    async def get_base_info(self, roleId: str, token: str, serverId: Optional[str] = None):
        header = await get_base_header()
        used_headers = await self.get_used_headers(cookie=token, uid=roleId)
        header.update(used_headers)

        data = {
            "gameId": WAVES_GAME_ID,
            "serverId": self.get_server_id(roleId, serverId),
            "roleId": roleId,
        }
        return await self._waves_request(BASE_DATA_URL, "POST", header, data=data)

    async def find_role_list(self, token: str, gameId: int):
        """获取角色列表"""
        header = await get_base_header()
        used_headers = await self.get_used_headers(cookie=token, uid="", needToken=True, game_id=gameId)
        header.update(used_headers)
        data = {
            "gameId": gameId,
        }
        return await self._waves_request(FIND_ROLE_LIST_URL, "POST", header, data=data)

    async def get_request_token(
        self, roleId: str, token: str, did: str, serverId: Optional[str] = None, game_id: int = WAVES_GAME_ID
    ) -> tuple[bool, str]:
        """请求token"""
        if game_id != WAVES_GAME_ID and not serverId:
            roles = await self.find_role_list(token, game_id)
            if roles.success and isinstance(roles.data, list):
                for role in roles.data:
                    if str(role.get("roleId")) == str(roleId):
                        serverId = role.get("serverId")
                        break
            if not serverId:
                return False, ""
        header = await get_base_header()
        header.update(
            {
                "token": token,
                "did": did,
                "b-at": "",
            }
        )
        data = {
            "serverId": self.get_server_id(roleId, serverId),
            "roleId": roleId,
        }
        raw_data = await self._waves_request(REQUEST_TOKEN, "POST", header, data=data)
        if raw_data.success and isinstance(raw_data.data, dict):
            if accessToken := raw_data.data.get("accessToken", ""):
                return True, accessToken

        return False, ""

    async def login(self, mobile: Union[int, str], code: str, did: str):
        """登录
        Args:
            mobile (Union[int, str]): 手机号
            code (str): 验证码
            did (str): 设备ID
        """
        header = await get_base_header()
        data = {
            "mobile": mobile,
            "code": code,
            "devCode": did,
        }
        return await self._waves_request(LOGIN_URL, "POST", header, data=data)

    async def _waves_request(
        self,
        url: str,
        method: Literal["GET", "POST"] = "GET",
        header: Optional[Mapping[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_data: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        renew_bat: bool = True,
    ) -> KuroApiResp[Union[str, Dict[str, Any], List[Any]]]:
        if header is None:
            header = await get_base_header()

        is_read = max_retries > 1 and urlsplit(url).path.startswith(READ_PATHS)
        url = self._url(url)
        proxy_url = self._proxy(sys._getframe(1).f_code.co_name)

        async def do_request(req_data, client_session: aiohttp.ClientSession) -> KuroApiResp[Any]:
            async with client_session.request(
                method,
                url=url,
                headers=header,
                params=params,
                json=json_data,
                data=req_data,
                proxy=proxy_url,
                timeout=timeout,
            ) as resp:
                try:
                    raw_data = await resp.json()
                except ContentTypeError:
                    _raw_data = await resp.text()
                    raw_data = {"code": -999, "data": _raw_data}

                if isinstance(raw_data, dict):
                    try:
                        raw_data["data"] = json.loads(raw_data.get("data", ""))
                    except Exception:
                        pass

                logger.debug(f"[鸣潮·API] url:[{url}] params:[{params}] headers:[{header}] data:[{req_data}] raw_data:{raw_data}")
                # 统一解析为 KuroApiResp
                return self.resp_model.model_validate(raw_data)

        async def solve_captcha():
            if not self.captcha_solver:
                return
            for _ in range(max_retries):
                try:
                    return await self.captcha_solver.solve()
                except CaptchaError as e:
                    logger.error(f"[鸣潮·API] url:[{url}] 验证码破解失败: {e}")

            return {"code": -999, "data": "验证码破解失败"}

        for attempt in range(max_retries):
            if is_read and attempt == 0:
                timeout, delay = ClientTimeout(total=4, connect=1.5 if proxy_url else None), 0.2
            else:
                timeout, delay = ClientTimeout(total=10), retry_delay
            try:
                client = await self.get_session(proxy=proxy_url and f"{proxy_url}#{attempt}")
                if not client:
                    logger.warning(f"[鸣潮·API] url:[{url}] 获取session失败")
                    continue

                response = await do_request(data, client)
                if (
                    self.renew_bat
                    and renew_bat
                    and response.is_bat_token_invalid
                    and (bat := await self.refresh_bat_by_value(header.get("b-at", "")))
                ):
                    header = {**header, "b-at": bat}
                    response = await do_request(data, client)

                res_data = response.data or {}
                if self.captcha_solver and isinstance(res_data, dict) and res_data.get("geeTest") is True:
                    seccode_data = await solve_captcha()
                    if isinstance(seccode_data, CaptchaResult):
                        seccode_data = seccode_data.model_dump_json()

                    if isinstance(seccode_data, dict):
                        seccode_data = json.dumps(seccode_data)

                    # 重试数据准备
                    retry_data = data.copy() if data else {}
                    retry_data["geeTestData"] = seccode_data
                    return await do_request(retry_data, client)
                elif isinstance(res_data, dict) and res_data.get("geeTest") is True:
                    logger.warning(f"[鸣潮·API] url:[{url}] 触发验证码！")
                    return self.resp_model(code=-104, msg="触发验证码！请联系主人查看", data=res_data)

                return response

            except aiohttp.ClientError as e:
                logger.warning(f"[鸣潮·API] url:[{url}] 网络请求失败, 尝试次数 {attempt + 1}", e)
                if attempt < max_retries - 1:
                    await asyncio.sleep(delay)
            except Exception as e:
                logger.warning(f"[鸣潮·API] url:[{url}] 发生未知错误, 尝试次数 {attempt + 1}", e)
                if attempt < max_retries - 1:
                    await asyncio.sleep(delay)

        return self.resp_model.err("请求服务器失败，已达最大重试次数", code=-999)


kuro_api = KuroApi()
