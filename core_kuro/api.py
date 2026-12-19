from gsuid_core.server import on_core_shutdown

from . import config
from .config import KuroConfig, login_command
from .login.deal import add_cookie, get_cookie, refresh_bind, delete_cookie, get_ck_and_devcode
from .utils.util import (
    get_public_ip,
    send_master_info,
    timed_async_cache,
    generate_random_string,
    send_master_info_maintenance,
)
from .login.login import get_url, code_login, page_login, login_success_msg
from .utils.cache import TimedCache
from .utils.constants import PGR_GAME_ID, WAVES_GAME_ID
from .login.cloud_login import cloud_login_entry
from .login.email_login import email_login_entry
from .utils.api.api_sdk import launcher_sdk
from .utils.api.requests import KuroApi, kuro_api
from .login.add_token_web import add_token_web, finish_add_token
from .utils.api.model.daily import (
    DailyData,
    TowerData,
    EnergyData,
    WeeklyData,
    LivenessData,
    BattlePassData,
    SlashTowerData,
    StoreEnergyData,
    WeeklyFrameData,
    WeeklyRougeData,
)
from .utils.api.model.gacha import GachaLog
from .utils.database.models import (
    WavesBind,
    WavesUser,
    WavesUserSdk,
    WavesSubscribe,
    WavesUserActivity,
    WavesStaminaRecord,
    auto_add_missing_columns,
)
from .utils.api.captcha.base import CaptchaResult, CaptchaSolver, RemoteCaptchaSolver
from .utils.api.request_util import (
    KURO_VERSION,
    PLATFORM_SOURCE,
    RespCode,
    ThrowMsg,
    KuroApiResp,
    get_base_header,
    get_community_header,
)
from .utils.api.model.account import (
    Box,
    Box2,
    KuroRoleInfo,
    AccountBaseInfo,
    KuroWavesUserInfo,
    GeneralGeetestData,
    GeneralV1SendPhoneCodeRequest,
)
from .utils.api.captcha.errors import CaptchaError, CaptchaLoadError, CaptchaVerifyError
from .utils.api.launcher_chain import fetch_launcher_panel

__all__ = [
    "login_command",
    "config",
    "KuroConfig",
    "WavesBind",
    "WavesUser",
    "WavesSubscribe",
    "WavesStaminaRecord",
    "WavesUserActivity",
    "WavesUserSdk",
    "auto_add_missing_columns",
    "WAVES_GAME_ID",
    "PGR_GAME_ID",
    "get_public_ip",
    "generate_random_string",
    "send_master_info",
    "send_master_info_maintenance",
    "timed_async_cache",
    "TimedCache",
    "KURO_VERSION",
    "PLATFORM_SOURCE",
    "KuroApiResp",
    "RespCode",
    "ThrowMsg",
    "get_base_header",
    "get_community_header",
    "KuroApi",
    "kuro_api",
    "launcher_sdk",
    "fetch_launcher_panel",
    "add_cookie",
    "refresh_bind",
    "delete_cookie",
    "get_cookie",
    "get_ck_and_devcode",
    "code_login",
    "page_login",
    "get_url",
    "login_success_msg",
    "email_login_entry",
    "add_token_web",
    "finish_add_token",
    "cloud_login_entry",
    "GeneralGeetestData",
    "GeneralV1SendPhoneCodeRequest",
    "Box",
    "Box2",
    "AccountBaseInfo",
    "KuroRoleInfo",
    "KuroWavesUserInfo",
    "EnergyData",
    "LivenessData",
    "BattlePassData",
    "TowerData",
    "SlashTowerData",
    "WeeklyData",
    "WeeklyRougeData",
    "WeeklyFrameData",
    "StoreEnergyData",
    "DailyData",
    "GachaLog",
    "CaptchaError",
    "CaptchaLoadError",
    "CaptchaVerifyError",
    "CaptchaResult",
    "CaptchaSolver",
    "RemoteCaptchaSolver",
]


@on_core_shutdown
async def _close_sessions():
    if kuro_api.captcha_solver:
        await kuro_api.captcha_solver.close()
    await launcher_sdk.close()
    for session in KuroApi._sessions.values():
        await session.close()
    KuroApi._sessions.clear()
