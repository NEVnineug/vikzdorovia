# Вік здоров'я — редизайн сайту vikzdorovia.com.ua

Статичний сайт (257 сторінок + 28 переадресацій), згенерований з повністю мігрованого контенту оригіналу.

<p><img src="preview/preview-desktop.png" width="68%" alt="Головна — десктоп"> <img src="preview/preview-mobile.png" width="23%" alt="Головна — мобільна версія"></p>

```
vikzdorovia-redesign/
├── site/                 ← готовий сайт (заливається на хостинг як є)
└── src/
    ├── build.py          ← генератор (Python 3 + Jinja2 + BeautifulSoup)
    ├── data.json         ← весь контент оригіналу: послуги, ціни, лікарі, пакети, статті, відео, партнери…
    ├── img-manifest.json ← зображення → адаптивні WebP (480/960/1600)
    ├── templates/        ← шаблони сторінок (base, home, service, doctor, article, prices…)
    ├── assets/
    │   ├── css/main.css  ← дизайн-система (токени, компоненти, адаптив)
    │   ├── js/main.js    ← інтерактив (меню, запис, пошук, фільтри, лайтбокс…) без залежностей
    │   ├── brand/        ← логотип у SVG (векторизований з оригіналу), фавікони
    │   ├── fonts/        ← Montserrat + Noto Sans (self-hosted, кирилиця)
    │   └── img/          ← оптимізовані WebP
    └── tools/images.py   ← конвертація оригінальних зображень у WebP
```

## Перегляд онлайн

**https://nevnineug.github.io/vikzdorovia/** — GitHub Pages. Оновлюється автоматично після кожного push у `main`
(`.github/workflows/pages.yml` збирає сайт із `src/` і публікує в гілку `gh-pages`).

## Збірка та перегляд

```bash
pip install jinja2 beautifulsoup4 lxml pillow
cd src && python3 build.py          # перегенерує ../site
cd ../site && python3 -m http.server 8080   # http://localhost:8080
```

Сайт також відкривається без сервера (file://) — посилання відносні.

Для розміщення не в корені домену (як на GitHub Pages) потрібна лише змінна `SITE_BASE` — вона потрібна сторінці 404:
`SITE_OUT=/шлях/до/виводу SITE_BASE=/vikzdorovia/ python3 build.py`.

## Структура (URL оригіналу збережено)

| Розділ | URL |
|---|---|
| Головна | `/` |
| Послуги: хаб, 19 напрямків, 112 сторінок послуг | `/services/…` |
| Ціни (773 позиції, пошук) | `/tsiny/` |
| Лікарі (29, фільтр за напрямком) | `/doctors/…` |
| Check-up пакети (8) | `/pakety/…` |
| Статті (74) | `/articles/…` |
| Про клініку, Медичний туризм, Контакти | `/pro-nas/`, `/medychnyj-turyzm/`, `/kontakty/` |
| Фото, Відео, 3D-тур, Партнери | `/photo/`, `/video/`, `/3d-tur/`, `/partners/` |
| Обладнання для косметології, Політика конфіденційності | `/nashe-obladnannya-dlya-kosmetologiyi/`, `/polityka-konfidentsijnosti/` |

Старі адреси (`/videos/*`, `/partners/*`, `/services/ginekologiya/` тощо) переадресовуються: HTML-заглушки + `site/_redirects` (формат Netlify/Cloudflare Pages; для Apache/Nginx — перенести у 301).

## SEO

Унікальні title/description, canonical, Open Graph (`og.jpg`), JSON-LD (MedicalClinic, Physician, MedicalWebPage, BreadcrumbList), `sitemap.xml`, `robots.txt`, alt для зображень, семантична розмітка.

## Що потрібно перед запуском

1. **Форми запису.** Відправляють POST на `/wp-admin/admin-ajax.php` (`action=ajax_order`, поля `name, phone, posluga, comment, email`) — як в оригіналі. Якщо WordPress не залишається, потрібен інший обробник (endpoint задається в `src/templates/_macros.html` та `main.js`). При помилці користувач бачить телефон для запису.
2. **Файли з оригінального домену.** 6 відео mp4, PDF/вкладення у статтях і 3D-тур посилаються на `https://vikzdorovia.com.ua/wp-content/…` — ці файли мають лишитися доступними (або перенести їх).
3. **Розбіжності в даних оригіналу — уточнити у клініки:**
   - на сторінці «Контакти» оригіналу є телефон (032) 288-03-17, а всюди інде — (032) 232-78-14 (використано останній);
   - два email: reception@vikzdorovia.com.ua та vikzdorovia@gmail.com (обидва показано на «Контактах»);
   - у пакета «Кардіологічний Check-UP» в оригіналі немає ціни (показано «Ціну уточнюйте»);
   - дві сторінки лікаря «Савка Тарас Богданович» (директор та анестезіолог) — збережено обидві;
   - дві майже однакові статті про шунтування барабанної перетинки — збережено обидві;
   - блок відгуків в оригіналі порожній — відгуки не додавалися (не вигадувалися).
4. Одне фото у форматі .heic (2021/07/img_6540.heic) не конвертується — пропущене.
