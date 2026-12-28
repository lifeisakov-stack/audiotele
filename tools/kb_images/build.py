"""Генерация картинок-инструкций для статей базы знаний.

Запуск:  python tools/kb_images/build.py   (нужен Node + Playwright)
Результат: public/kb-img/<статья>.png и bot/kb_images.json (версии для сброса кеша Telegram).
"""
import hashlib
import html
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import art  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public" / "kb-img"

FOOT = {
    "rg": ("Не помогло?", "Сообщите РГ или дежурному оператору — они создадут заявку IT-специалисту в Admin 24"),
    "it": ("Устанавливает IT-специалист", "Сообщите РГ или дежурному оператору — они создадут заявку в Admin 24"),
    "remote": ("Не получилось?", "Пн–Пт 9:00–18:00 — @ATL_Support_Bot · вечером и в выходные — @ATJiraBot"),
}

# stem: (иллюстрация, заголовок, подзаголовок, [(эмодзи, шаг, пояснение)], подвал, колонки)
SPECS = {
    "00_kuda_obrashatsya": (art.route, "Куда обращаться", "Если проблему не получается решить самостоятельно", [
        ("🙋", "Вы", "Попробуйте инструкцию из бота"),
        ("🧑‍💼", "РГ или дежурный", "Сообщите им о проблеме"),
        ("📝", "Заявка в Admin 24", "РГ создаёт заявку"),
        ("🛠", "IT-специалист", "Решает проблему"),
    ], None, 4),
    "01_mikrofon": (art.headset, "Не работает микрофон", "Клиент не слышит оператора", [
        ("🔴", "Красная лампочка", "На пульте гарнитуры горит красный — нажмите кнопку микрофона"),
        ("🌐", "Проверка на сайте", "webcammictest.com/ru/mic → «Начать» → скажите что-нибудь"),
        ("🎧", "Naumen", "Себя слышно на сайте? Выберите гарнитуру в настройках звука Naumen"),
    ], "rg", 3),
    "05_net_zvuka_v_naushnikah": (art.mute, "Нет звука в наушниках", "Оператор не слышит клиента", [
        ("🎵", "Включите музыку", "Есть ли звук в наушниках?"),
        ("🔈", "Значок динамика", "Внизу справа выберите Headset Earphone (GUV3000)"),
        ("🎧", "Naumen", "Та же гарнитура в настройках звука Naumen"),
    ], "rg", 3),
    "10_ne_vidit_garnituru": (art.usb, "Компьютер не видит гарнитуру", "Нет ни звука, ни микрофона", [
        ("🔌", "Другой USB", "Переподключите гарнитуру, лучше сзади системного блока"),
        ("🔈", "Выбор устройства", "Гарнитура выбрана в Windows и в Naumen"),
        ("🔄", "Перезагрузка", "Перезагрузите компьютер"),
    ], "rg", 3),
    "11_ploho_slyshno_klienta": (art.waves, "Клиента плохо слышно", "Звук прерывается, шумы, эхо", [
        ("🔌", "Кабель", "Нет перегибов, штекер вставлен плотно"),
        ("🌐", "Интернет", "Не тормозят ли сайты"),
        ("🗂", "Лишние программы", "Закройте всё ненужное"),
    ], "rg", 3),
    "12_klient_ploho_slyshit": (art.phone_low, "Клиент плохо слышит вас", "Тихо, шумы или голос прерывается", [
        ("🎙", "Микрофон у рта", "Не отогнут ли микрофон гарнитуры"),
        ("🌐", "Проверка на сайте", "webcammictest.com/ru/mic"),
        ("🔊", "Громкость", "Громкость микрофона в параметрах звука Windows"),
    ], "rg", 3),
    "20_problemy_s_naushnikami": (art.headset, "Проблемы с гарнитурой", "Grandstream GUV3000", [
        ("🔴", "Пульт гарнитуры", "Красная лампочка гореть не должна — нажмите кнопку микрофона"),
        ("🔈", "Значок динамика", "Устройство: Headset Earphone (Grandstream GUV3000)"),
    ], "rg", 2),
    "04_ne_vklyuchaetsya_pk": (art.pc, "Не включается компьютер", "Нет изображения, «комп не работает»", [
        ("🔌", "Питание", "Кабель подключён к компьютеру и к розетке"),
        ("⏻", "Кнопка", "Горит или мигает при нажатии?"),
        ("🖥", "Монитор", "Включён и подключён к питанию"),
    ], "rg", 3),
    "07_kompyuter_zavis": (art.frozen, "Компьютер завис", "Не реагирует на мышь и клавиатуру", [
        ("⏳", "Подождите", "1–2 минуты — иногда отвисает сам"),
        ("⌨️", "Ctrl+Alt+Delete", "Диспетчер задач → «Снять задачу»"),
        ("🔄", "Перезагрузка", "Если не помогло — перезагрузите"),
    ], "rg", 3),
    "08_kompyuter_tormozit": (art.slow, "Компьютер тормозит", "Программы долго открываются", [
        ("🗂", "Закройте лишнее", "Ненужные программы и вкладки браузера"),
        ("🔄", "Перезагрузка", "Перезагрузите компьютер"),
    ], "rg", 2),
    "09_mysh_klaviatura": (art.mouse_kb, "Не работает мышь или клавиатура", "Курсор не двигается, буквы не печатаются", [
        ("🔌", "Кабель", "Переподключите в другой USB-разъём"),
        ("🔋", "Беспроводные", "Батарейки и USB-приёмник на месте"),
    ], "rg", 2),
    "13_net_izobrazheniya_na_monitore": (art.blank_monitor, "Монитор не показывает", "Компьютер работает, а экран чёрный", [
        ("💡", "Индикатор", "Монитор включён, лампочка горит"),
        ("🔌", "Питание", "Кабель питания монитора"),
        ("🔗", "Видеокабель", "Плотно вставлен с обеих сторон"),
    ], "rg", 3),
    "14_siniy_ekran_oshibka": (art.bsod, "Синий экран или ошибка", "Компьютер сам перезагружается", [
        ("📸", "Сфотографируйте", "Снимите ошибку на телефон"),
        ("🔄", "Перезагрузка", "Перезагрузите компьютер"),
        ("🧑‍💼", "Повторилось?", "Покажите фото РГ или дежурному"),
    ], "rg", 3),
    "02_naumen": (art.softphone, "Naumen не запускается", "Софтфон не открывается", [
        ("🔄", "Перезагрузка", "Перезагрузите компьютер"),
        ("▶️", "Запуск", "Снова откройте Naumen"),
        ("⚠️", "Только звук", "Можно менять лишь гарнитуру — остальные настройки не трогайте"),
    ], "rg", 3),
    "03_dostupy": (art.lock, "Нет доступа", "Не пускает в программу, забыт пароль, блокировка", [
        ("🚫", "Не подбирайте", "Неверные попытки могут заблокировать учётную запись"),
        ("🧑‍💼", "Сообщите РГ", "Или дежурному оператору"),
        ("📝", "Admin 24", "РГ создаст заявку IT-специалисту"),
    ], None, 3),
    "06_net_interneta": (art.router, "Нет интернета", "Не открываются сайты и программы", [
        ("🌐", "Другие сайты", "Открывается ли хоть что-то?"),
        ("🔗", "Сетевой кабель", "Крестик или «!» на значке сети — интернета нет"),
        ("🔄", "Перезагрузка", "Перезагрузите компьютер"),
    ], "rg", 3),
    "21_snyatie_har_fajla": (art.browser, "Как снять HAR-файл", "Если сайт работает с ошибками", [
        ("🗂", "Вкладка с сайтом", "Откройте сайт с ошибкой"),
        ("⌨️", "F12", "Откроется панель разработчика"),
        ("📡", "Network", "Раздел «Сеть»"),
        ("☑️", "Preserve log", "Поставьте галочку"),
        ("🔁", "Повторите", "Ошибку на сайте или F5"),
        ("⬇️", "Export HAR", "Сохраните и передайте РГ"),
    ], None, 3),
    "24_rdp_udalit_uchetku": (art.rdp, "Удалить сохранённую учётку RDP", "Подставляется чужой или старый логин", [
        ("⌨️", "Win+R → mstsc", "Откроется окно подключения"),
        ("⚙️", "Показать параметры", "Выберите нужный компьютер"),
        ("🗑", "«удалить»", "Ссылка под именем пользователя"),
        ("🔐", "Или: Диспетчер учётных данных", "Учётные данные Windows → TERMSRV/… → «Удалить»"),
    ], "rg", 2),
    "15_vpn_udalennaya_rabota": (art.vpn, "VPN для удалённой работы", "OpenVPN · 1.sarkor — основной, 2.uztel — резервный", [
        ("🖱", "Правый клик", "Значок OpenVPN у часов → «1.sarkor» → «Подключиться»"),
        ("🔑", "Логин и пароль", "Из Telegram или файла на рабочем столе, галочка «Запомнить»"),
        ("🟢", "Зелёный — готово", "Можно работать"),
        ("🟡", "Жёлтый?", "Проверьте данные, роутер и кабель; «Отключиться» → 2.uztel"),
    ], "rg", 2),
    "22_ustanovka_antivirusa_eset": (art.shield, "Антивирус ESET дома", "Только для удалённой работы — в офисе уже установлен", [
        ("📦", "Распакуйте", "Архив Nod32.rar"),
        ("💿", "Установите", "Файл .msi (eea_5_nt64_rus)"),
        ("🔄", "Update.exe", "Загрузит обновления"),
        ("📅", "Каждую неделю", "Запускайте Update.exe снова"),
    ], "rg", 2),
    "23_udalenka_2_0": (art.home, "Удалёнка 2.0", "Подключение к рабочему месту из дома", [
        ("📂", "Распакуйте", "Audiotele-101 на рабочий стол"),
        ("🛡", "SmartScreen", "«Подробнее» → «Выполнить в любом случае»"),
        ("🔑", "Вход", "Логин и пароль; если домен не AUDIOTELE — логин@audiotele.ru"),
        ("🦠", "Удаляет антивирус?", "Журнал защиты → разрешить программу"),
    ], "remote", 2),
    "18_ustanovka_dcc": (art.audit, "Программа DCC", "Прослушивание звонков для аудиторов", [
        ("🎧", "Для аудиторов", "Слушать звонки операторов"),
        ("🔐", "Нужны права админа", "Сами не устанавливайте"),
        ("🧑‍💼", "Нужна DCC?", "Или не открывается — сообщите РГ"),
    ], "it", 3),
    "19_ustanovka_agent_avaya": (art.agent, "Первый вход в «Агент»", "Работает вместе с Avaya one-X", [
        ("👤", "Логин", "Ваш ПИН"),
        ("🔑", "Пароль", "Внимательно! Неверный пароль блокирует ПИН"),
        ("☎️", "Экстент", "Ваш внутренний номер, как в Avaya one-X"),
        ("🖥", "Сервер", "AT1"),
    ], "it", 2),
    "17_sertifikat_ais_gorod_bashkortostan_ssk": (art.cert, "Сертификат АИС Город и ССК", "Для сайта sn.aisgorod.ru — один на два проекта", [
        ("🌐", "Сайт просит сертификат?", "Или не открывается"),
        ("🚫", "Сами не ставьте", "Сертификат устанавливает IT"),
        ("🧑‍💼", "Сообщите РГ", "Они создадут заявку"),
    ], "it", 3),
    "16_arhivaciya_pochty_outlook": (art.mail, "Архивация почты Outlook", "Если ящик переполнен", [
        ("💾", "Диск MyDrive (M:)", "\\\\atl-uz-srv-02\\distr$ → MyDrive.bat"),
        ("📁", "Файл Archive", "Файл → Настройка учётных записей → Файлы данных → Добавить"),
        ("⚙️", "Автоархивация", "Параметры → Дополнительно: каждые 3 дня, старше 3 мес."),
        ("▶️", "Первый запуск", "Инструменты → Очистить почтовый ящик → Автоархивация"),
    ], "rg", 2),
}

CSS = """
*{box-sizing:border-box;margin:0}
body{width:1200px;font-family:Inter,sans-serif;background:#f8f4fc;color:#22182c}
.card{width:1200px;padding:36px;background:#f8f4fc}
.hero{position:relative;overflow:hidden;border-radius:36px;color:#fff;display:flex;align-items:center;
  background:linear-gradient(135deg,#7a3aab 0%,#662d91 40%,#4d1975 100%);padding:40px 44px;min-height:300px}
.hero:before{content:"";position:absolute;width:420px;height:420px;border-radius:50%;right:-120px;top:-180px;
  background:radial-gradient(circle at 30% 30%,#ff4fb5,#ec008c);opacity:.85}
.hero:after{content:"";position:absolute;width:160px;height:160px;border-radius:50%;left:46%;bottom:-90px;
  background:radial-gradient(circle at 30% 30%,#b77ce0,#8a4cc0);opacity:.8}
.txt{position:relative;z-index:1;flex:1;padding-right:20px}
.tag{display:inline-block;font-size:18px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;
  background:rgba(255,255,255,.16);padding:8px 16px;border-radius:999px;margin-bottom:18px}
h1{font-size:54px;line-height:1.08;font-weight:800;letter-spacing:-.01em}
.sub{font-size:24px;color:#e7d8f5;margin-top:14px;line-height:1.35}
.art{position:relative;z-index:1;width:330px;height:275px;flex:none}
.art svg{width:100%;height:100%;filter:drop-shadow(0 18px 30px rgba(30,10,50,.35))}
.steps{display:grid;gap:20px;margin-top:24px}
.step{background:#fff;border:2px solid #ece4f3;border-radius:28px;padding:26px 26px 24px;position:relative}
.num{position:absolute;top:-2px;right:-2px;width:58px;height:58px;border-radius:0 28px 0 22px;background:#ec008c;color:#fff;
  font-size:28px;font-weight:800;display:flex;align-items:center;justify-content:center}
.emo{width:68px;height:68px;border-radius:20px;background:#ece0f6;font-size:38px;display:flex;align-items:center;justify-content:center;margin-bottom:16px}
.step b{display:block;font-size:27px;font-weight:800;color:#4d1975;line-height:1.2;margin-bottom:8px;padding-right:40px}
.step span{font-size:22px;color:#5f526b;line-height:1.35}
.c4 .step{padding:22px 20px}.c4 .step b{font-size:23px}.c4 .step span{font-size:19px}
.foot{margin-top:24px;border-radius:28px;padding:24px 30px;display:flex;align-items:center;gap:22px;color:#fff;
  background:linear-gradient(90deg,#ec008c,#c40074)}
.foot .i{width:60px;height:60px;border-radius:50%;background:rgba(255,255,255,.2);font-size:32px;display:flex;align-items:center;justify-content:center;flex:none}
.foot b{font-size:26px;font-weight:800;display:block}.foot span{font-size:21px;opacity:.95}
.brand{display:flex;justify-content:space-between;align-items:center;margin-top:20px;color:#8f84a0;font-size:18px;font-weight:600}
.brand i{font-style:normal;color:#ec008c;font-weight:800}
"""


def page(spec) -> str:
    draw, title, sub, steps, foot, cols = spec
    e = html.escape
    cells = "".join(
        f'<div class="step"><div class="num">{i}</div><div class="emo">{emo}</div><b>{e(t)}</b><span>{e(d)}</span></div>'
        for i, (emo, t, d) in enumerate(steps, 1))
    footer = ""
    if foot:
        icon = {"rg": "🧑‍💼", "it": "🛠", "remote": "🏠"}[foot]
        ft, fd = FOOT[foot]
        footer = f'<div class="foot"><div class="i">{icon}</div><div><b>{e(ft)}</b><span>{e(fd)}</span></div></div>'
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="card" id="card">'
            f'<div class="hero"><div class="txt"><div class="tag">Инструкция · IT Аудиотеле</div><h1>{e(title)}</h1>'
            f'<div class="sub">{e(sub)}</div></div><div class="art">{draw()}</div></div>'
            f'<div class="steps c{cols}" style="grid-template-columns:repeat({cols},1fr)">{cells}</div>{footer}'
            f'<div class="brand"><span>Техподдержка <i>аудиотеле</i></span><span>База знаний IT-службы</span></div>'
            f'</div></body></html>')


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / "_html"
    tmp.mkdir(exist_ok=True)
    for stem, spec in SPECS.items():
        (tmp / f"{stem}.html").write_text(page(spec), encoding="utf-8")
    subprocess.run(["node", str(Path(__file__).with_name("shoot.js")), str(tmp), str(OUT)], check=True)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    versions = {p.stem: hashlib.sha1(p.read_bytes()).hexdigest()[:8] for p in sorted(OUT.glob("*.png"))}
    (ROOT / "bot" / "kb_images.json").write_text(json.dumps(versions, indent=1, ensure_ascii=False) + "\n")
    print(f"готово: {len(versions)} картинок")


if __name__ == "__main__":
    main()
