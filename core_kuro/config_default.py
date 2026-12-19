from typing import Dict

from gsuid_core.data_store import get_res_path
from gsuid_core.utils.plugins_config.models import (
    GSC,
    GsImageConfig,
    GsIntConfig,
    GsStrConfig,
    GsBoolConfig,
    GsListStrConfig,
)

CONFIG_DEFAULT: Dict[str, GSC] = {
    "WavesLoginUrl": GsStrConfig(
        "库洛登录url",
        "库洛登录页面地址，留空使用核心地址",
        "",
        secret=True,
    ),
    "WavesLoginUrlSelf": GsBoolConfig(
        "强制【库洛登录url】为自己的域名",
        "外置登录服务请关闭；自己穿透或 VPS 反代请打开",
        False,
    ),
    "WavesTencentWord": GsBoolConfig(
        "登录链接用腾讯文档重定向",
        "登录链接用腾讯文档重定向",
        False,
    ),
    "WavesQRLogin": GsBoolConfig(
        "开启后，登录链接变成二维码",
        "开启后，登录链接变成二维码，用浏览器扫描",
        False,
    ),
    "WavesLoginForward": GsBoolConfig(
        "开启后，登录链接变为转发消息",
        "开启后，登录链接变为转发消息",
        False,
    ),
    "KuroUrlProxyUrl": GsStrConfig(
        "库洛域名代理（重载生效）",
        "库洛域名代理（重载生效）",
        "",
    ),
    "LocalProxyUrl": GsStrConfig(
        "本地代理地址",
        "本地代理地址",
        "",
        secret=True,
    ),
    "NeedProxyFunc": GsListStrConfig(
        "需要代理的函数",
        "需要代理的函数",
        ["get_role_detail_info"],
        options=[
            "all",
            "get_role_detail_info",
        ],
    ),
    "HideUid": GsBoolConfig(
        "隐藏uid",
        "开启后，所有渲染卡片中显示的UID将以 前2位 + **** + 后2位 的形式显示",
        False,
    ),
    "ActiveUserDays": GsIntConfig(
        "活跃账号认定天数",
        "在此天数内有使用记录的账号被认定为活跃账号",
        42,
        10000,
    ),
    "CaptchaProvider": GsStrConfig(
        "验证码提供方（重启生效）",
        "验证码提供方",
        "",
        options=["ttorc"],
    ),
    "CaptchaAppKey": GsStrConfig(
        "验证码提供方appkey",
        "验证码提供方appkey",
        "",
        secret=True,
    ),
}

show_path = get_res_path(["core_kuro", "show"])

SHOW_CONFIG: Dict[str, GSC] = {
    "LoginIndexHtmlPath": GsStrConfig(
        "登录页面HTML路径，一般不用改，可直接上传",
        "自定义登录页面HTML文件路径，请自行确保模板格式正确，尤其注意在移动端显示良好",
        str(show_path / "index.html"),
    ),
    "LoginIndexEmailHtmlPath": GsStrConfig(
        "邮箱登录页面HTML路径，一般不用改，可直接上传",
        "自定义邮箱登录页面HTML文件路径，请自行确保模板格式正确，尤其注意在移动端显示良好",
        str(show_path / "index_email.html"),
    ),
    "LoginIndexCloudHtmlPath": GsStrConfig(
        "抽卡登录页面HTML路径，一般不用改，可直接上传",
        "自定义抽卡登录页面HTML文件路径，请自行确保模板格式正确，尤其注意在移动端显示良好",
        str(show_path / "index_cloud.html"),
    ),
    "LoginIndexTokenHtmlPath": GsStrConfig(
        "添加Token页面HTML路径，一般不用改，可直接上传",
        "自定义添加Token页面HTML文件路径，请自行确保模板格式正确",
        str(show_path / "index_token.html"),
    ),
    "LoginIndexTokenHtmlUpload": GsImageConfig(
        "上传添加Token页面模板（上传格式html）",
        "",
        str(show_path / "index_token.html"),
        str(show_path),
        "index_token",
        "html",
    ),
    "Login404HtmlPath": GsStrConfig(
        "404页面HTML路径，一般不用改，可直接上传",
        "自定义404页面HTML文件路径，请自行确保模板格式正确，尤其注意在移动端显示良好",
        str(show_path / "404.html"),
    ),
    "LoginIndexHtmlUpload": GsImageConfig(
        "上传登录页面模板（上传格式html）",
        "",
        str(show_path / "index.html"),
        str(show_path),
        "index",
        "html",
    ),
    "LoginIndexEmailHtmlUpload": GsImageConfig(
        "上传邮箱登录页面模板（上传格式html）",
        "",
        str(show_path / "index_email.html"),
        str(show_path),
        "index_email",
        "html",
    ),
    "LoginIndexCloudHtmlUpload": GsImageConfig(
        "上传抽卡登录页面模板（上传格式html）",
        "",
        str(show_path / "index_cloud.html"),
        str(show_path),
        "index_cloud",
        "html",
    ),
    "Login404HtmlUpload": GsImageConfig(
        "上传404页面模板（上传格式html）",
        "",
        str(show_path / "404.html"),
        str(show_path),
        "404",
        "html",
    ),
}
