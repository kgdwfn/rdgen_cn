import logging
import re

from django import forms
from PIL import Image

from .versions import is_supported_version, latest_release_version, version_choices

logger = logging.getLogger(__name__)

# App/company names are interpolated into single/double-quoted bash sed
# scripts in every generator workflow: & \ | corrupt the substitution
# silently, ' " $ ` break shell quoting, CR/LF break sed addressing.
UNSAFE_NAME_CHARS = re.compile(r'[&\\|\'"$`\r\n]')

# Theme colours are interpolated into 0xAARRGGBB Dart literals by the
# workflow patch. Accept the same forms a user types in a colour picker, but
# only ever forward a canonical #RRGGBB (blank means "stock RustDesk colour").
HEX_COLOR_RE = re.compile(r'^#?[0-9A-Fa-f]{6}$')

class VersionChoiceField(forms.ChoiceField):
    """ChoiceField backed by the official RustDesk releases.

    The choices are refreshed from GitHub, but validation accepts any release
    tag of 1.5.0 or newer.  That keeps a submission valid when the lookup was
    stale or unavailable while the page was open.
    """

    def valid_value(self, value):
        return is_supported_version(value)

class GenerateForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Choices are fetched (and cached) from the official releases so new
        # versions show up without a code change. The default is the newest
        # stable release, never a pre-release or master.
        version_field = self.fields['version']
        version_field.choices = version_choices()
        version_field.initial = latest_release_version()

    sh_secret_field = forms.CharField(required=False)
    #Platform
    platform = forms.ChoiceField(choices=[('windows','Windows 64 位'),('windows-x86','Windows 32 位'),('linux','Linux'),('android','Android'),('macos','macOS')], initial='windows')
    version = VersionChoiceField(
        choices=[],
        initial='',
        help_text=(
            "版本来自 RustDesk 官方发布记录，预发布版会标注。"
            "'master' 为开发版本（每夜构建），包含最新功能，但稳定性可能较差。"
        ),
    )
    delayFix = forms.BooleanField(initial=True, required=False)

    #General
    exename = forms.CharField(label="EXE 文件名", required=True)
    appname = forms.CharField(label="自定义应用名称", required=False)
    direction = forms.ChoiceField(widget=forms.RadioSelect, choices=[
        ('incoming', '仅允许呼入'),
        ('outgoing', '仅允许主动连接'),
        ('both', '双向')
    ], initial='both')
    installation = forms.ChoiceField(label="禁用安装", choices=[
        ('installationY', '否，启用安装'),
        ('installationN', '是，禁用安装')
    ], initial='installationY')
    settings = forms.ChoiceField(label="禁用设置", choices=[
        ('settingsY', '否，启用设置'),
        ('settingsN', '是，禁用设置')
    ], initial='settingsY')
    androidappid = forms.CharField(label="自定义 Android 应用 ID（安装后的身份标识；留空则使用 com.carriez.flutter_hbb）", required=False)

    #Custom Server
    serverIP = forms.CharField(label="主机", required=False)
    serverPort = forms.CharField(label="端口", required=False)
    apiServer = forms.CharField(label="API 服务器", required=False)
    key = forms.CharField(label="密钥", required=False)
    urlLink = forms.CharField(label="链接自定义地址", required=False)
    downloadLink = forms.CharField(label="更新下载自定义地址", required=False)
    compname = forms.CharField(label="公司名称",required=False)

    #Visual
    iconfile = forms.FileField(label="自定义应用图标（.png 格式）", required=False, widget=forms.FileInput(attrs={'accept': 'image/png'}))
    logofile = forms.FileField(label="自定义应用 Logo（.png 格式）", required=False, widget=forms.FileInput(attrs={'accept': 'image/png'}))
    privacyfile = forms.FileField(label="自定义隐私画面（.png 格式）", required=False, widget=forms.FileInput(attrs={'accept': 'image/png'}))
    iconbase64 = forms.CharField(required=False)
    logobase64 = forms.CharField(required=False)
    privacybase64 = forms.CharField(required=False)
    theme = forms.ChoiceField(choices=[
        ('light', '浅色'),
        ('dark', '深色'),
        ('system', '跟随系统')
    ], initial='system')
    themeDorO = forms.ChoiceField(choices=[('default', '默认'),('override', '覆盖')], initial='default')
    # Blank = keep the stock RustDesk colour. The workflows apply these to the
    # Flutter theme via .github/patches/themeColors.py.
    themeColor = forms.CharField(
        label="强调色", required=False,
        widget=forms.TextInput(attrs={
            'placeholder': '#0071FF（默认）', 'class': 'hex-color',
            'spellcheck': 'false', 'autocomplete': 'off',
        }))
    themeSurfaceLight = forms.CharField(
        label="浅色背景色", required=False,
        widget=forms.TextInput(attrs={
            'placeholder': '#EFEFF2（默认）', 'class': 'hex-color',
            'spellcheck': 'false', 'autocomplete': 'off',
        }))
    themeSurfaceDark = forms.CharField(
        label="深色背景色", required=False,
        widget=forms.TextInput(attrs={
            'placeholder': '#18191E（默认）', 'class': 'hex-color',
            'spellcheck': 'false', 'autocomplete': 'off',
        }))
    themeMeColor = forms.CharField(
        label="ID / \u201c我\u201d 颜色", required=False,
        widget=forms.TextInput(attrs={
            'placeholder': '#21790B（默认）', 'class': 'hex-color',
            'spellcheck': 'false', 'autocomplete': 'off',
        }))

    #Security
    passApproveMode = forms.ChoiceField(choices=[('password','通过密码接受会话'),('click','通过点击接受会话'),('password-click','同时通过密码和点击接受会话')],initial='password-click')
    verificationMethod = forms.ChoiceField(choices=[('use-permanent-password','仅使用永久密码'),('use-both-passwords','同时使用两种密码'),('use-temporary-password','使用一次性密码')],initial='use-both-passwords', required=False)
    permanentPassword = forms.CharField(widget=forms.PasswordInput(), required=False)
    #runasadmin = forms.ChoiceField(choices=[('false','No'),('true','Yes')], initial='false')
    denyLan = forms.BooleanField(initial=False, required=False)
    enableDirectIP = forms.BooleanField(initial=False, required=False)
    #ipWhitelist = forms.BooleanField(initial=False, required=False)
    autoClose = forms.BooleanField(initial=False, required=False)

    #Permissions
    permissionsType = forms.ChoiceField(choices=[('custom', '自定义'),('full', '完全访问'),('view','仅屏幕共享')], initial='custom')
    enableKeyboard =  forms.BooleanField(initial=True, required=False)
    enableClipboard = forms.BooleanField(initial=True, required=False)
    enableFileTransfer = forms.BooleanField(initial=True, required=False)
    enableAudio = forms.BooleanField(initial=True, required=False)
    enableTCP = forms.BooleanField(initial=True, required=False)
    enableRemoteRestart = forms.BooleanField(initial=True, required=False)
    enableRecording = forms.BooleanField(initial=True, required=False)
    enableBlockingInput = forms.BooleanField(initial=True, required=False)
    enableRemoteModi = forms.BooleanField(initial=False, required=False)
    hidecm = forms.BooleanField(initial=False, required=False)
    enablePrinter = forms.BooleanField(initial=True, required=False)
    enableCamera = forms.BooleanField(initial=True, required=False)
    enableTerminal = forms.BooleanField(initial=True, required=False)

    #Other
    removeWallpaper = forms.BooleanField(initial=True, required=False)

    allowDrmCapture = forms.BooleanField(
        label="允许 DRM 屏幕捕获（Linux/Wayland）",
        initial=False,
        required=False,
        help_text=(
            "仅适用于 RustDesk 1.5.4 及以上版本。该选项会在客户端强制设置 "
            "allow-drm-capture=Y，使 Wayland 会话跳过屏幕共享提示并可捕获登录界面。"
            "对于不含 DRM 后端的构建无效。"
        ),
    )

    defaultManual = forms.CharField(widget=forms.Textarea, required=False)
    overrideManual = forms.CharField(widget=forms.Textarea, required=False)

    #custom added features
    xOffline = forms.BooleanField(initial=False, required=False)
    removeNewVersionNotif = forms.BooleanField(initial=False, required=False)

    def clean_iconfile(self):
        logger.info("checking icon")
        image = self.cleaned_data['iconfile']
        if image:
            try:
                # Open the image using Pillow
                img = Image.open(image)

                # Check if the image is a PNG (optional, but good practice)
                if img.format != 'PNG':
                    raise forms.ValidationError("只允许上传 PNG 图片。")

                # Get image dimensions
                width, height = img.size

                # Check for square dimensions
                if width != height:
                    raise forms.ValidationError("自定义应用图标必须为正方形。")
                
                return image
            except OSError:  # Handle cases where the uploaded file is not a valid image
                raise forms.ValidationError("图标文件无效。")
            except Exception as e: # Catch any other image processing errors
                raise forms.ValidationError(f"处理图标时出错：{e}")

    def _reject_unsafe_name_chars(self, field):
        value = self.cleaned_data.get(field, '')
        if value and UNSAFE_NAME_CHARS.search(value):
            raise forms.ValidationError(
                "包含构建脚本不支持的字符"
                "（& \\ | ' \" $ `、换行符）。"
            )
        return value

    def clean_appname(self):
        return self._reject_unsafe_name_chars('appname')

    def clean_compname(self):
        return self._reject_unsafe_name_chars('compname')

    def clean_verificationMethod(self):
        return self.cleaned_data.get('verificationMethod') or 'use-both-passwords'

    def _clean_hex_color(self, field):
        """Accept #RRGGBB or RRGGBB; return canonical #RRGGBB or ''."""
        value = (self.cleaned_data.get(field) or '').strip()
        if not value:
            return ''
        if not HEX_COLOR_RE.match(value):
            raise forms.ValidationError(
                "请输入 6 位十六进制颜色值（如 #0071FF），"
                "或留空以使用 RustDesk 默认颜色。"
            )
        return '#' + value.lstrip('#').upper()

    def clean_themeColor(self):
        return self._clean_hex_color('themeColor')

    def clean_themeSurfaceLight(self):
        return self._clean_hex_color('themeSurfaceLight')

    def clean_themeSurfaceDark(self):
        return self._clean_hex_color('themeSurfaceDark')

    def clean_themeMeColor(self):
        return self._clean_hex_color('themeMeColor')
