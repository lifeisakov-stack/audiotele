"""Плоские SVG-иллюстрации в фирменных цветах Аудиотеле (viewBox 0 0 240 200)."""

P, PD, K, L, W = "#662d91", "#4d1975", "#ec008c", "#ece0f6", "#ffffff"
G, Y, R = "#2ecc71", "#f5b800", "#ff3b3b"


def _svg(body: str) -> str:
    return f'<svg viewBox="0 0 240 200" xmlns="http://www.w3.org/2000/svg">{body}</svg>'


def _monitor(screen: str = "", x: int = 40, y: int = 30, w: int = 160, h: int = 108) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{W}"/>'
            f'<rect x="{x+8}" y="{y+8}" width="{w-16}" height="{h-16}" rx="6" fill="{PD}"/>'
            f'<rect x="{x+w/2-12}" y="{y+h}" width="24" height="22" fill="{L}"/>'
            f'<rect x="{x+w/2-40}" y="{y+h+20}" width="80" height="10" rx="5" fill="{W}"/>{screen}')


def headset() -> str:
    return _svg(
        f'<path d="M60 110 V95 a60 60 0 0 1 120 0 V110" fill="none" stroke="{W}" stroke-width="12" stroke-linecap="round"/>'
        f'<rect x="42" y="100" width="34" height="52" rx="14" fill="{K}"/>'
        f'<rect x="164" y="100" width="34" height="52" rx="14" fill="{K}"/>'
        f'<path d="M58 150 Q70 182 110 178" fill="none" stroke="{W}" stroke-width="7" stroke-linecap="round"/>'
        f'<circle cx="114" cy="178" r="8" fill="{W}"/>'
        f'<path d="M181 152 Q186 175 200 180" fill="none" stroke="{L}" stroke-width="4"/>'
        f'<rect x="196" y="170" width="36" height="22" rx="7" fill="{W}"/>'
        f'<circle cx="207" cy="181" r="5" fill="{R}"/><circle cx="207" cy="181" r="10" fill="{R}" opacity=".25"/>'
        f'<rect x="216" y="178" width="10" height="6" rx="3" fill="{P}"/>')


def mic() -> str:
    return _svg(
        f'<rect x="96" y="28" width="48" height="88" rx="24" fill="{W}"/>'
        f'<rect x="106" y="44" width="28" height="4" rx="2" fill="{L}"/><rect x="106" y="56" width="28" height="4" rx="2" fill="{L}"/>'
        f'<rect x="106" y="68" width="28" height="4" rx="2" fill="{L}"/>'
        f'<path d="M80 96 a40 40 0 0 0 80 0" fill="none" stroke="{K}" stroke-width="9" stroke-linecap="round"/>'
        f'<rect x="115" y="136" width="10" height="26" fill="{K}"/><rect x="92" y="160" width="56" height="10" rx="5" fill="{K}"/>'
        f'<path d="M58 60 q-14 24 0 48 M40 48 q-22 36 0 72" fill="none" stroke="{L}" stroke-width="6" stroke-linecap="round"/>'
        f'<path d="M182 60 q14 24 0 48 M200 48 q22 36 0 72" fill="none" stroke="{L}" stroke-width="6" stroke-linecap="round"/>')


def mute() -> str:
    return _svg(
        f'<path d="M50 110 V95 a70 70 0 0 1 140 0 V110" fill="none" stroke="{W}" stroke-width="12" stroke-linecap="round"/>'
        f'<rect x="32" y="100" width="40" height="60" rx="16" fill="{K}"/><rect x="168" y="100" width="40" height="60" rx="16" fill="{K}"/>'
        f'<circle cx="120" cy="120" r="30" fill="{W}"/>'
        f'<path d="M106 120 h6 l10 -10 v20 l-10 -10" fill="{P}"/>'
        f'<path d="M127 113 l12 14 M139 113 l-12 14" stroke="{R}" stroke-width="5" stroke-linecap="round"/>')


def usb() -> str:
    return _svg(
        f'<rect x="28" y="40" width="96" height="120" rx="12" fill="{W}"/>'
        f'<rect x="40" y="56" width="72" height="8" rx="4" fill="{L}"/><rect x="40" y="72" width="72" height="8" rx="4" fill="{L}"/>'
        f'<rect x="52" y="104" width="22" height="10" rx="2" fill="{PD}"/><rect x="78" y="104" width="22" height="10" rx="2" fill="{PD}"/>'
        f'<circle cx="76" cy="140" r="8" fill="{G}"/>'
        f'<path d="M210 60 C 200 140, 150 110, 120 110" fill="none" stroke="{K}" stroke-width="7" stroke-linecap="round" stroke-dasharray="2 12"/>'
        f'<rect x="188" y="32" width="36" height="30" rx="6" fill="{K}"/><rect x="196" y="20" width="20" height="14" rx="2" fill="{W}"/>'
        f'<path d="M150 150 a14 14 0 1 1 20 0" fill="none" stroke="{L}" stroke-width="5" stroke-linecap="round"/><path d="M160 138 v-14" stroke="{L}" stroke-width="5" stroke-linecap="round"/>')


def waves() -> str:
    return _svg(
        f'<path d="M20 100 h30 l12 -40 l14 80 l14 -60 l10 40" fill="none" stroke="{W}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M140 100 l12 -30 l14 60 l12 -40 l10 20 h32" fill="none" stroke="{W}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" opacity=".6"/>'
        f'<path d="M110 60 l-8 20 h12 l-8 22" fill="none" stroke="{K}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="120" cy="160" r="12" fill="{K}"/><path d="M114 160 h12" stroke="{W}" stroke-width="4"/>')


def phone_low() -> str:
    return _svg(
        f'<rect x="70" y="18" width="100" height="168" rx="20" fill="{W}"/>'
        f'<rect x="80" y="38" width="80" height="120" rx="8" fill="{PD}"/>'
        f'<circle cx="120" cy="80" r="20" fill="{L}"/><path d="M98 128 a22 22 0 0 1 44 0" fill="{L}"/>'
        f'<rect x="100" y="170" width="40" height="6" rx="3" fill="{L}"/>'
        f'<rect x="186" y="120" width="10" height="16" rx="3" fill="{K}"/><rect x="200" y="106" width="10" height="30" rx="3" fill="{K}" opacity=".35"/>'
        f'<rect x="214" y="90" width="10" height="46" rx="3" fill="{K}" opacity=".2"/>'
        f'<text x="30" y="80" font-size="44" font-weight="800" fill="{K}" font-family="Inter">?</text>')


def pc() -> str:
    return _svg(
        _monitor(x=20, y=34, w=140, h=96)
        + f'<rect x="172" y="30" width="54" height="140" rx="10" fill="{W}"/>'
        f'<circle cx="199" cy="62" r="14" fill="{L}"/><circle cx="199" cy="62" r="20" fill="{K}" opacity=".25"/>'
        f'<path d="M199 52 v10 M192 57 a10 10 0 1 0 14 0" fill="none" stroke="{K}" stroke-width="4" stroke-linecap="round"/>'
        f'<rect x="184" y="100" width="30" height="5" rx="2" fill="{L}"/><rect x="184" y="112" width="30" height="5" rx="2" fill="{L}"/>'
        f'<path d="M199 170 q0 20 -30 22" fill="none" stroke="{L}" stroke-width="4"/>')


def blank_monitor() -> str:
    return _svg(
        _monitor()
        + f'<text x="120" y="96" font-size="34" font-weight="800" fill="{L}" text-anchor="middle" font-family="Inter" opacity=".5">?</text>'
        f'<path d="M200 120 C 230 140, 230 180, 190 190" fill="none" stroke="{K}" stroke-width="6" stroke-linecap="round"/>'
        f'<rect x="178" y="182" width="16" height="12" rx="2" fill="{K}"/>'
        f'<circle cx="188" cy="128" r="5" fill="{G}"/>')


def frozen() -> str:
    return _svg(
        _monitor()
        + f'<g transform="translate(120 84)" stroke="{W}" stroke-width="5" stroke-linecap="round">'
        f'<path d="M0 -30 V30 M-26 -15 L26 15 M-26 15 L26 -15"/>'
        f'<path d="M-8 -24 L0 -16 L8 -24 M-8 24 L0 16 L8 24" fill="none"/></g>'
        f'<rect x="150" y="104" width="40" height="14" rx="7" fill="{K}"/><text x="170" y="115" font-size="10" fill="{W}" text-anchor="middle" font-family="Inter" font-weight="700">Ctrl+Alt+Del</text>')


def slow() -> str:
    return _svg(
        f'<path d="M40 150 a80 80 0 0 1 160 0" fill="none" stroke="{W}" stroke-width="18" stroke-linecap="round"/>'
        f'<path d="M40 150 a80 80 0 0 1 22 -55" fill="none" stroke="{K}" stroke-width="18" stroke-linecap="round"/>'
        f'<path d="M120 150 L70 112" stroke="{K}" stroke-width="8" stroke-linecap="round"/><circle cx="120" cy="150" r="12" fill="{W}"/>'
        f'<text x="120" y="190" font-size="20" font-weight="800" fill="{W}" text-anchor="middle" font-family="Inter">медленно…</text>')


def mouse_kb() -> str:
    keys = "".join(f'<rect x="{30+i*22}" y="{108+j*20}" width="16" height="14" rx="3" fill="{L}"/>'
                   for j in range(3) for i in range(6))
    return _svg(
        f'<rect x="20" y="96" width="148" height="76" rx="12" fill="{W}"/>{keys}'
        f'<rect x="178" y="80" width="46" height="74" rx="23" fill="{W}"/><path d="M201 80 v26" stroke="{L}" stroke-width="3"/>'
        f'<rect x="198" y="92" width="6" height="12" rx="3" fill="{K}"/>'
        f'<path d="M201 80 C 201 40, 140 60, 120 30" fill="none" stroke="{K}" stroke-width="5" stroke-linecap="round"/>'
        f'<rect x="104" y="18" width="26" height="18" rx="4" fill="{K}"/>')


def bsod() -> str:
    return _svg(
        f'<rect x="30" y="24" width="180" height="124" rx="12" fill="{W}"/><rect x="38" y="32" width="164" height="108" rx="6" fill="#1f6feb"/>'
        f'<text x="54" y="80" font-size="40" fill="{W}" font-family="Inter" font-weight="700">:(</text>'
        f'<rect x="54" y="94" width="120" height="6" rx="3" fill="{W}" opacity=".7"/><rect x="54" y="106" width="90" height="6" rx="3" fill="{W}" opacity=".5"/>'
        f'<rect x="150" y="118" width="70" height="62" rx="12" fill="{K}"/><circle cx="185" cy="149" r="16" fill="{W}"/><circle cx="185" cy="149" r="8" fill="{P}"/>'
        f'<rect x="160" y="124" width="14" height="8" rx="3" fill="{W}"/>')


def softphone() -> str:
    return _svg(
        f'<rect x="30" y="26" width="150" height="150" rx="16" fill="{W}"/><rect x="30" y="26" width="150" height="28" rx="14" fill="{K}"/>'
        f'<circle cx="46" cy="40" r="4" fill="{W}"/><circle cx="60" cy="40" r="4" fill="{W}"/>'
        f'<path d="M80 92 c0 30 22 52 52 52 l8 -14 l-18 -10 l-8 8 c-10 -4 -18 -12 -22 -22 l8 -8 l-10 -18 z" fill="{P}"/>'
        f'<circle cx="190" cy="140" r="34" fill="{K}"/>'
        f'<path d="M176 140 a14 14 0 1 0 6 -11" fill="none" stroke="{W}" stroke-width="5" stroke-linecap="round"/><path d="M178 122 l4 8 l-9 1" fill="none" stroke="{W}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')


def lock() -> str:
    return _svg(
        f'<path d="M84 96 V70 a36 36 0 0 1 72 0 V96" fill="none" stroke="{W}" stroke-width="14"/>'
        f'<rect x="64" y="92" width="112" height="88" rx="18" fill="{K}"/>'
        f'<circle cx="120" cy="128" r="12" fill="{W}"/><rect x="115" y="134" width="10" height="24" rx="5" fill="{W}"/>'
        f'<text x="200" y="70" font-size="26" font-weight="800" fill="{L}" font-family="Inter">***</text>')


def router() -> str:
    return _svg(
        f'<rect x="40" y="110" width="160" height="50" rx="14" fill="{W}"/>'
        f'<circle cx="64" cy="135" r="5" fill="{G}"/><circle cx="82" cy="135" r="5" fill="{G}"/><circle cx="100" cy="135" r="5" fill="{R}"/>'
        f'<rect x="60" y="72" width="8" height="40" rx="4" fill="{W}"/><rect x="172" y="72" width="8" height="40" rx="4" fill="{W}"/>'
        f'<path d="M96 70 a34 34 0 0 1 48 0 M84 56 a52 52 0 0 1 72 0" fill="none" stroke="{L}" stroke-width="7" stroke-linecap="round"/>'
        f'<circle cx="120" cy="84" r="6" fill="{L}"/>'
        f'<path d="M150 160 v20 q0 10 20 10 h20" fill="none" stroke="{K}" stroke-width="6" stroke-linecap="round"/>'
        f'<path d="M198 182 l12 12 M210 182 l-12 12" stroke="{R}" stroke-width="5" stroke-linecap="round"/>')


def browser() -> str:
    return _svg(
        f'<rect x="20" y="26" width="200" height="140" rx="14" fill="{W}"/><rect x="20" y="26" width="200" height="26" rx="13" fill="{L}"/>'
        f'<circle cx="36" cy="39" r="4" fill="{K}"/><circle cx="50" cy="39" r="4" fill="{Y}"/><circle cx="64" cy="39" r="4" fill="{G}"/>'
        f'<rect x="132" y="52" width="88" height="114" fill="{PD}"/>'
        + "".join(f'<rect x="140" y="{64+i*16}" width="{70-i*9}" height="7" rx="3" fill="{L}" opacity=".7"/>' for i in range(5))
        + f'<rect x="34" y="70" width="84" height="10" rx="5" fill="{L}"/><rect x="34" y="88" width="60" height="10" rx="5" fill="{L}"/>'
        f'<rect x="40" y="120" width="56" height="34" rx="10" fill="{K}"/><text x="68" y="143" font-size="18" font-weight="800" fill="{W}" text-anchor="middle" font-family="Inter">F12</text>'
        f'<circle cx="200" cy="170" r="22" fill="{K}"/><path d="M200 158 v20 M191 170 l9 9 l9 -9" fill="none" stroke="{W}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')


def vpn() -> str:
    return _svg(
        f'<path d="M120 20 l70 26 v50 c0 46 -34 76 -70 88 c-36 -12 -70 -42 -70 -88 v-50 z" fill="{W}"/>'
        f'<path d="M98 100 V86 a22 22 0 0 1 44 0 V100" fill="none" stroke="{P}" stroke-width="9"/>'
        f'<rect x="88" y="96" width="64" height="50" rx="10" fill="{K}"/><circle cx="120" cy="118" r="7" fill="{W}"/>'
        f'<rect x="10" y="150" width="58" height="40" rx="8" fill="{PD}"/><rect x="18" y="156" width="42" height="24" rx="3" fill="{G}"/>'
        f'<rect x="172" y="150" width="58" height="40" rx="8" fill="{PD}"/><rect x="180" y="156" width="42" height="24" rx="3" fill="{Y}"/>'
        f'<path d="M30 176 l8 6 l14 -14" fill="none" stroke="{W}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="201" y="174" font-size="16" font-weight="800" fill="{PD}" text-anchor="middle" font-family="Inter">!</text>')


def shield() -> str:
    return _svg(
        f'<path d="M120 18 l74 28 v52 c0 48 -36 80 -74 92 c-38 -12 -74 -44 -74 -92 v-52 z" fill="{W}"/>'
        f'<path d="M120 36 l56 21 v40 c0 36 -27 60 -56 70 z" fill="{L}"/>'
        f'<path d="M88 104 l22 22 l44 -48" fill="none" stroke="{K}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="206" cy="166" r="22" fill="{K}"/><path d="M196 166 a10 10 0 1 0 4 -8" fill="none" stroke="{W}" stroke-width="4" stroke-linecap="round"/>'
        f'<path d="M198 152 l2 7 l-7 1" fill="none" stroke="{W}" stroke-width="4" stroke-linecap="round"/>')


def home() -> str:
    return _svg(
        f'<path d="M30 96 L120 24 L210 96" fill="none" stroke="{W}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<rect x="50" y="90" width="140" height="94" rx="8" fill="{W}"/>'
        f'<rect x="72" y="112" width="96" height="58" rx="6" fill="{PD}"/><rect x="62" y="170" width="116" height="8" rx="4" fill="{K}"/>'
        f'<path d="M100 141 l14 -14 l14 14 M114 127 v26" fill="none" stroke="{K}" stroke-width="0"/>'
        f'<circle cx="120" cy="140" r="12" fill="{G}"/><path d="M114 140 l4 4 l8 -8" fill="none" stroke="{W}" stroke-width="3" stroke-linecap="round"/>'
        f'<path d="M176 58 v-26 h18 v40" fill="{K}"/>')


def audit() -> str:
    bars = "".join(f'<rect x="{40+i*14}" y="{100-h}" width="8" height="{2*h}" rx="4" fill="{W}"/>'
                   for i, h in enumerate([10, 24, 36, 18, 44, 28, 12, 34, 22, 8]))
    return _svg(bars + f'<circle cx="176" cy="128" r="32" fill="none" stroke="{K}" stroke-width="10"/>'
                f'<path d="M198 152 l24 26" stroke="{K}" stroke-width="12" stroke-linecap="round"/>'
                f'<text x="176" y="136" font-size="22" font-weight="800" fill="{W}" text-anchor="middle" font-family="Inter">DCC</text>')


def agent() -> str:
    return _svg(
        f'<rect x="34" y="22" width="172" height="156" rx="16" fill="{W}"/>'
        f'<rect x="34" y="22" width="172" height="30" rx="15" fill="{P}"/><text x="120" y="43" font-size="14" font-weight="700" fill="{W}" text-anchor="middle" font-family="Inter">Авторизация</text>'
        + "".join(f'<text x="50" y="{76+i*24}" font-size="11" font-weight="700" fill="{P}" font-family="Inter">{t}</text>'
                  f'<rect x="104" y="{64+i*24}" width="88" height="16" rx="5" fill="{L}"/>'
                  for i, t in enumerate(["ПИН", "Пароль", "Экстент", "Сервер"]))
        + f'<text x="112" y="148" font-size="11" font-weight="700" fill="{P}" font-family="Inter">AT1</text>'
        f'<rect x="80" y="160" width="80" height="12" rx="6" fill="{K}"/>')


def cert() -> str:
    return _svg(
        f'<rect x="26" y="30" width="170" height="124" rx="10" fill="{W}"/><rect x="36" y="40" width="150" height="104" rx="6" fill="none" stroke="{L}" stroke-width="3"/>'
        f'<rect x="56" y="62" width="110" height="9" rx="4" fill="{P}"/><rect x="56" y="82" width="90" height="7" rx="3" fill="{L}"/><rect x="56" y="96" width="70" height="7" rx="3" fill="{L}"/>'
        f'<path d="M168 150 l-10 40 l18 -10 l18 10 l-10 -40" fill="{K}"/><circle cx="176" cy="138" r="24" fill="{K}"/><circle cx="176" cy="138" r="14" fill="{W}"/>'
        f'<path d="M170 138 l5 5 l9 -10" fill="none" stroke="{K}" stroke-width="4" stroke-linecap="round"/>')


def mail() -> str:
    return _svg(
        f'<rect x="20" y="40" width="120" height="84" rx="10" fill="{W}"/><path d="M20 50 l60 40 l60 -40" fill="none" stroke="{K}" stroke-width="7" stroke-linejoin="round"/>'
        f'<path d="M140 82 C 170 82, 170 120, 186 126" fill="none" stroke="{L}" stroke-width="5" stroke-dasharray="3 9" stroke-linecap="round"/>'
        f'<rect x="150" y="120" width="76" height="62" rx="10" fill="{K}"/><rect x="150" y="112" width="76" height="18" rx="6" fill="{W}"/>'
        f'<rect x="176" y="140" width="24" height="7" rx="3" fill="{W}"/>'
        f'<text x="188" y="172" font-size="16" font-weight="800" fill="{W}" text-anchor="middle" font-family="Inter">M:</text>'
        f'<text x="80" y="164" font-size="15" font-weight="700" fill="{L}" text-anchor="middle" font-family="Inter">старше 3 мес.</text>')


def route() -> str:
    def node(x, y, emoji, label):
        return (f'<circle cx="{x}" cy="{y}" r="26" fill="{W}"/><text x="{x}" y="{y+9}" font-size="24" text-anchor="middle">{emoji}</text>'
                f'<text x="{x}" y="{y+46}" font-size="12" font-weight="700" fill="{W}" text-anchor="middle" font-family="Inter">{label}</text>')
    arrow = lambda x: f'<path d="M{x} 80 h22 m-8 -7 l8 7 l-8 7" fill="none" stroke="{K}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    return _svg(node(30, 80, "🙋", "Вы") + arrow(60) + node(112, 80, "🧑‍💼", "РГ / дежурный")
                + arrow(142) + node(196, 80, "🛠", "IT") +
                f'<rect x="78" y="146" width="84" height="30" rx="15" fill="{K}"/>'
                f'<text x="120" y="166" font-size="13" font-weight="800" fill="{W}" text-anchor="middle" font-family="Inter">Admin 24</text>')


def rdp() -> str:
    return _svg(
        _monitor(x=20, y=28, w=150, h=100)
        + f'<rect x="38" y="46" width="114" height="64" rx="6" fill="{W}"/>'
        f'<rect x="38" y="46" width="114" height="14" rx="6" fill="{P}"/>'
        f'<text x="95" y="57" font-size="9" font-weight="700" fill="{W}" text-anchor="middle" font-family="Inter">Учётные данные</text>'
        f'<text x="48" y="77" font-size="9" font-weight="700" fill="{P}" font-family="Inter">TERMSRV/…</text><rect x="48" y="84" width="60" height="8" rx="4" fill="{L}"/>'
        f'<text x="114" y="104" font-size="9" font-weight="700" fill="{K}" font-family="Inter">удалить</text>'
        f'<circle cx="192" cy="120" r="30" fill="{K}"/>'
        f'<circle cx="182" cy="112" r="9" fill="none" stroke="{W}" stroke-width="5"/><path d="M188 118 l16 16 m-6 -6 l5 -5" stroke="{W}" stroke-width="5" stroke-linecap="round"/>'
        f'<circle cx="214" cy="92" r="13" fill="{W}"/><path d="M208 86 l12 12 M220 86 l-12 12" stroke="{R}" stroke-width="4" stroke-linecap="round"/>')
