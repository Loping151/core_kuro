import json
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from msgspec import to_builtins

from gsuid_core.data_store import get_res_path
from gsuid_core.logger import logger
from gsuid_core.utils.plugins_config.gs_config import StringConfig

from .config_default import CONFIG_DEFAULT, SHOW_CONFIG, show_path

MAIN_PATH = show_path.parent


def _migrate():
    marker = MAIN_PATH / ".migrated"
    if marker.exists():
        return

    old = get_res_path() / "XutheringWavesUID"
    for name, defaults in (("config.json", CONFIG_DEFAULT), ("show_config.json", SHOW_CONFIG)):
        target = MAIN_PATH / name
        source = old / name
        if target.exists():
            continue
        previous = json.loads(source.read_text(encoding="utf-8")) if source.is_file() else {}
        values = to_builtins(defaults)
        for key, item in values.items():
            value = previous.get(key, {}).get("data", item["data"])
            if name == "show_config.json":
                if key.endswith("Upload"):
                    continue
                path = Path(value)
                if path.parent.parts[-2:] == ("XutheringWavesUID", "show"):
                    value = str(show_path / path.name)
            item["data"] = value
        if name == "show_config.json":
            for page in (old / "show").glob("*.html"):
                if page.is_file() and not (show_path / page.name).exists():
                    shutil.copy2(page, show_path)
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(values, ensure_ascii=False, indent=4), encoding="utf-8")
        temp.replace(target)
    marker.touch()
    logger.info("[core_kuro] 配置和登录模板初始化完成")


_migrate()
KuroConfig = StringConfig(
    "core_kuro",
    MAIN_PATH / "config.json",
    CONFIG_DEFAULT,
)

ShowConfig = StringConfig(
    "库洛登录页面",
    MAIN_PATH / "show_config.json",
    SHOW_CONFIG,
)

waves_templates = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"))

# 热重载后沿用其他插件已登记的回调
_STATE_KEY = "__core_kuro_config__"
_previous = sys.modules.get(_STATE_KEY)
success = getattr(_previous, "success", None)
language = getattr(_previous, "language", None)
cloud = getattr(_previous, "cloud", None)
stamina = getattr(_previous, "stamina", None)
sys.modules[_STATE_KEY] = sys.modules[__name__]


def login_prefix(ev=None):
    from gsuid_core.sv import SL, get_plugin_available_prefix

    if ev and ev.command and ev.command in ev.raw_text:
        return ev.raw_text.split(ev.command, 1)[0].strip()
    for name in ("XutheringWavesUID", "PGRUID", "RoverSign"):
        if name in SL.plugins and SL.plugins[name].enabled:
            return get_plugin_available_prefix(name)


def login_command(ev=None) -> str:
    prefix = login_prefix(ev)
    if prefix is None:
        return "安装鸣潮、战双或库洛签到插件后登录"
    return f"【{prefix}登录】"
