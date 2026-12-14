# Gaya KL AUTO SB - STYLE 1 (gaya rasmi, versi 11 Dis 2026, kemas kini v7 + Honda City)

**Style 1 = promo Proton X50 v7.** Video rujukan: `renders/KLAUTOSB_X50_Promo7_Marketplace_1x1.mp4` + `renders/KLAUTOSB_X50_Promo7_Feed_4x5.mp4`
(`videos/x50p7.json` untuk 9:16/4:5, `videos/x50p7sq.json` untuk 1:1).
Contoh unit terkini: Honda City 2024 (`renders/KLAUTOSB_HondaCity2024_Feed_4x5.mp4`, `videos/city24.json`). Templat: `videos/contoh.json` (9:16 / 4:5) dan `videos/contoh_sq.json` (1:1).

### Rupa (HUD kekal, `"hud": {...}`)
- **Tajuk kekal di atas sepanjang video:** `brand` kecil (PROTON) -> `model` besar (X50 EXECUTIVE) -> `variant` kecil (FACELIFT 2026)
  -> pil merah **SAMBUNG BAYAR** yang lebar (`pill_big`, CSS `padding: 10px 150px 14px`). Nama model ringkas.
- **2 kad kecil di bawah:** DEPOSIT dan BULANAN · N TAHUN (`cards`). Kad **tidak** muncul awal: setiap harga **menghentak besar di tengah** bila disebut
  (label pil merah + angka putih bergaris merah dikira naik, gegelang, bunyi hentakan + ka-ching), kemudian **terbang turun masuk ke kadnya** dan kad bersinar.
  Kunci babak: `"hud_drop": <index kad>`, `"hud_drop_at"` (saat dari mula babak), `"hud_drop_hold"` (berapa lama di tengah).
- **Cop rata (tidak condong) di bawah, betul-betul atas kad:** `hook_curtain` + `"curtain": false`, `stamp`, `stamp_fx`, `"stamp_rot": 0`, `"stamp_sub_gap": 1.25`,
  `stamp_top` (9:16: **1090** dengan `"stamp_sub_gap": 1.6` supaya cop, baris kecil dan kad tidak bertindih; 1:1: 1108). Merah, garis putih, tanpa bingkai/latar (CSS `#sNstamp`). Baris kecil di bawah cop: `"stamp_sub": [[teks, cue], ...]`.
- **Tiada kad merah pembuka, tiada nombor telefon, tiada perbandingan atas skrin, tiada "syarat utama", tiada "kereta dah ada owner".**
- Gambar: awal kereta **putih & silver** (montage), kemudian hitam. `"zoom": "soft"`, `"music": "cinema"`, `"intro_sfx": false`.

### Skrip (suara Ashraf 1.12x) - 6 babak, ~35 saat
1. Montage putih/silver: *"Ini dia <MODEL>, untuk dijual secara sambung bayar."* (terus model, intro pendek ~5 s)
2. *"Deposit? RMx."* -> `hud_drop: 0`
3. *"Bulanan pula, RMy. Loan N tahun. Kereta baru, jualan koyak plastik."* -> `hud_drop: 1`
4. Cop **BUKAN SUBMIT LOAN BARU** (cue "bukan") + baris "Agreement terus dengan owner": *"Bukan submit loan baru. Agreement terus dengan owner."*
5. `"head": "process"`, tajuk PROSES 1 JAM, langkah Sign agreement / Bayar deposit / Bawa balik kereta:
   *"Prosesnya mudah. Dalam masa satu jam, tandatangan perjanjian, bayar deposit, dan terus boleh bawa balik kereta!"*
6. Cop **PM UNTUK LOKASI** (cue "berminat") + "Serius & ada deposit sahaja": *"Berminat dengan kereta ni? Yang serius dan dah ada deposit, baru PM ya."*

### Sebutan (tulis dalam ayat ElevenLabs)
- Huruf **V** pada nama varian (V Spec) = **"Vee"** (bunyi "viy"), bukan "vi". Nombor ditulis penuh: "sepuluh ribu ringgit", "seribu lapan puluh tiga ringgit", "satu poin lima".
- Babak 4-6 (bukan submit loan baru, proses 1 jam, PM lokasi) boleh guna semula rakaman `assets/audio/x50p7_el/el_3..el_5`; hanya babak 1-3 dirakam baru setiap unit.

### Saiz
- **Marketplace 1:1 1080x1080 (hanya bila diminta):** `*sq.json` - tajuk padat, **gambar kereta penuh lebar** (`.kb .contain` lebar 1080, tinggi 700, `object-fit: cover`, `photo_top` 560),
  proses dalam jalur bawah. Render 9:16 kemudian `ffmpeg -vf crop=1080:1080:0:420`.
- **Feed FB & IG 4:5 1080x1350 (saiz utama):** dari render 9:16, `ffmpeg -vf crop=1080:1350:0:285`.
- Reels & Stories 9:16 (pilihan): render 9:16 terus.

---

# STYLE 2 - Kad Spec Minimal (Feed 4:5, disimpan 14 Dis 2026)

**Rujukan:** `renders/KLAUTOSB_HondaHRV2025_KadSpec_Feed_4x5.mp4` (`videos/spec_hrv25_feed.json`). Templat: `videos/contoh_kadspec.json`.
Bina dengan `python3 tools/specs.py --video NAMA` (bukan build.py) -> `NAMA.html` 1080x1350 terus (tiada crop).

### Rupa
- **Minimalist & formal:** hanya putih dan kelabu (`"theme": "minimal"`). **Tiada merah**, tiada grid/vignette/bucu, tiada glow.
- **Tajuk atas (satu sahaja):** "SAMBUNG BAYAR" kelabu jarak huruf lebar, bawahnya **model besar** (cth HONDA HR-V RS e:HEV). **Tiada "KL AUTO SB"**, tiada tulisan model berganda.
- **Kad gambar di kiri** (600x820, `card_top` 236), bingkai nipis. **Jangan zoom:** `"fit": "contain"` - kereta nampak penuh, ruang lebih diisi latar kabur gelap.
  Video jalan dipotong ke 3:4 sahaja. Tukar gambar = fade biasa. Tag kecil gelap di bucu atas kad, pil info (BUKAN SUBMIT LOAN BARU, PROSES 1 JAM, PM UNTUK LOKASI) gelap di bawah kad.
- **Lajur info di kanan:** DEPOSIT dan BULANAN **statik dari awal** (`"prices_static": true`), hanya membesar sekejap bila disebut.
  Bawahnya chip BAKI LOAN (2 baris, guna `\n`), kemudian pil MILEAGE / DUE DATE / INSURANS & ROADTAX yang muncul bila disebut.
- **Sarikata:** kotak gelap biasa, tulisan putih (`"cap_style": "box"`), di bawah kad (`caps_top` 1128).
- Suara Ashraf (`voice_from`: folder suara sedia ada dengan `vo_N.wav` + `vo_timings.json`), muzik cinema, 6 babak seperti Style 1.

---

# Style 1 versi awal (v3, arkib)


Video rujukan: promo Proton X50 v3
(`renders/KLAUTOSB_X50_Promo3_*.mp4`, `videos/x50p3.json` + `videos/x50p3sq.json`). Templat: `videos/contoh.json` (9:16 / 4:5) dan `videos/contoh_sq.json` (1:1).

### Rupa (HUD kekal, `"hud": {...}`)
- **Tajuk kekal di atas sepanjang video:** `brand` kecil (PROTON) -> `model` besar memanjang (X50 EXECUTIVE) -> `variant` kecil (FACELIFT 2026)
  -> pil merah lebar **SAMBUNG BAYAR** (`pill`, `pill_big`). Nama model ringkas, jangan panjang.
- **2 kad kecil di bawah, kekal:** DEPOSIT RMx dan BULANAN · N TAHUN RMy (`cards`); naik + kira naik pada awal, bersinar bila disebut (`hud_pulse`, `hud_pulse_at`).
- Tulisan saiz kemas, tidak menutup kereta. **Tiada kad merah pembuka, tiada nombor telefon, tiada perbandingan atas skrin.**
- **Cop BUKAN SUBMIT LOAN** menghentak masuk mengejut pada "Sambung bayar pula" (babak 2: `hook_curtain` + `"curtain": false`, `stamp`, `stamp_fx`):
  tulisan merah besar dengan garis putih, **tanpa bingkai dan tanpa latar** (CSS `#s1stamp` dalam `css`).
- Gambar: 10-15 saat awal kereta **putih & silver** (montage), kemudian hitam/warna unit. `"zoom": "soft"`, `"music": "cinema"`, `"intro_sfx": false`.

### Skrip (suara Ashraf, dilajukan 1.12x dengan ffmpeg atempo)
1. *"Nak pakai SUV baru, tanpa pening loan bank? Ada satu unit <MODEL>, sambung bayar berdeposit."* (tiada "syarat utama")
2. *"Bezanya jelas. Beli cara biasa, kena mohon loan bank, tunggu kelulusan, prosesnya lama. Sambung bayar pula, cuma deposit, agreement terus dengan owner, dan terus bawa balik kereta."* + cop BUKAN SUBMIT LOAN.
3. *"Bulanan pula, RMy. Loan N tahun. Kereta baru, jualan koyak plastik."*
4. *"Berminat dengan kereta ni? Yang serius dan dah ada deposit, baru PM ya."* + senarai ✓ (`"head": "specs"`): deposit, bukan loan baru, agreement terus owner, bulanan.

### 3 saiz setiap video
- **Marketplace 1:1 1080x1080:** `*sq.json` (susun atur rapat jalur y 420-1500), render 9:16 kemudian `ffmpeg -vf crop=1080:1080:0:420`.
- **Feed FB & IG 4:5 1080x1350:** dari render 9:16, `ffmpeg -vf crop=1080:1350:0:285`.
- **Reels & Stories 9:16 1080x1920.**

---

# Gaya lama (arkib, sebelum 11 Dis 2026 - jangan guna sebagai lalai)

Gaya rumah untuk video promosi kereta *sambung bayar / lease to own* KL AUTO SB. **Versi rasmi terkini ialah video
Proton S70 3 warna v5** (`renders/KLAUTOSB_S70_3_Warna_v5.mp4`, `videos/s70v3.json`) dan X50 3 warna v4 (`videos/x50warna.json`); templatnya `videos/contoh.json`.
Lalai untuk semua unit seterusnya:
- **Hook:** suara syarat utama (deposit, IC, lesen; serius sahaja PM; tengok sampai habis) + **kad deposit profesional** (`badge`), tanpa cop dan tanpa panel SYARAT UTAMA.
- **Nombor WhatsApp: 012-297 9744** (`"cta": {"phone": "012-297 9744"}`).
- **Sebutan:** "model" = "mo-del"; "plate V" = "plate vi".
- Bahagian lain ikut gaya X50 Jade Grey v4 di bawah (kad warna, BAWAH MARKET, agreement beranimasi, 4 langkah, dokumen termasuk DEPOSIT).
Semua unit seterusnya ikut gaya ini secara lalai:

- **Gambar:** gambar showroom yang disediakan pemilik (kereta atas lantai showroom gelap) dipakai **penuh, tidak dipotong** (`fit_width`).
  `"photo_top"` pada babak menurunkan gambar supaya tulisan, cop atau kad tidak menutup kereta. Gambar depan 3/4 yang lebar sesuai untuk babak deposit/agreement.
  Jika hanya ada gambar asal (luar), guna `"soft_bg"` untuk kaburkan latar. Latar showroom buatan (kereta dipotong) **tidak** digunakan.
- **Pembukaan lalai (baru): hook SYARAT UTAMA** (lihat di bawah). Pilihan lama: ayat hook berbeza + cop **WAJIB ADA DEPOSIT** dihentak bila disebut (`hook_curtain` + `"curtain": false`,
  `"stamp": ["WAJIB ADA DEPOSIT", "wajib"], "stamp_size": 60`). Suara: *"... Ingat ya, wajib ada deposit. Tiada deposit, tak perlu PM."*
  Satu cop sahaja (tiada kad kuning). Tulisan SAMBUNG BAYAR / LEASE TO OWN / tag model sejak frame 0. Tiada baris warna (COLOR).
- **Tanpa bunyi pembukaan** (`"intro_sfx": false`); hanya bunyi hentakan cop.
- **Kamera lembut** (`"zoom": "soft"`).
- **Deposit:** tag **BAWAH MARKET**, suara *"Deposit? RMx sahaja. Ini bawah market."*
- **Plate V:** tulis `plate V`, sebut "plate vi".
- **Agreement beranimasi**, **animasi 4 langkah** (semakan dokumen dahulu).
- **Penutup:** `docs` = IC, LESEN, BIL AIR/API, **DEPOSIT**; suara *"Sediakan IC, lesen, bil air atau api, dan deposit. Deposit wajib ya, tiada deposit tak perlu PM."*; `cta.meta` = model kereta.

- **Hook syarat utama (`"hook_checks"`):** panel SYARAT UTAMA dengan ✓ Deposit RMx, IC, Lesen (setiap baris menyala bila disebut) + cop **DEPOSIT WAJIB RMx**.
  Suara: *"Syarat utama sambung bayar kereta <MODEL> ni, cuma deposit RMx, IC dan lesen sahaja. Yang serius dan dah ada deposit, baru PM ya. Kalau tiada deposit, tak perlu PM dulu. Tengok video ni sampai habis, dan fahamkan dulu ya."*
  Penutup `docs` = IC, LESEN, DEPOSIT. Contoh: `videos/s70v2.json`.

- **Pilihan warna (`"color_cars": [[gambar, LABEL, cue], ...]`, `color_top`):** kereta kecil sebenar (dipotong) dalam kad muncul satu demi satu bila warna disebut, dengan bunyi pop.
- **Cop latar putih:** `"stamp_white": true` (tulisan dan bingkai merah atas latar putih).

- **Kad deposit profesional (`"badge": [LABEL, NILAI, ayat kecil]`, `badge_top`) — LALAI BARU untuk hook:** garisan merah melintas, panel kaca gelap terbuka dari tengah,
  label DEPOSIT WAJIB, angka dikira naik, ayat kecil (cth "Ready deposit & serius sahaja PM"), panel rapat bawah tag (badge_top ~545) dan kilauan; bunyi whoosh + ka-ching. Ganti cop (pemilik mahu nampak profesional)
  dan tiada panel SYARAT UTAMA (IC & lesen cukup disebut dalam suara). Contoh: `videos/x50warna.json`.

- **Hook potongan laju (`"hook_reel": [gambar1, gambar2, gambar3]`, `reel_dur` 0.42s):** 3 sudut kereta bertukar laju dengan kilat putih + whoosh sebelum mendarat pada gambar utama.
- **Babak VS (`"head": "versus"`):** kad BELI BIASA (✕ kelabu) lawan SAMBUNG BAYAR (✓ hijau), baris menyala ikut perkataan; akhirnya kad sambung bayar membesar dengan cahaya hijau + ka-ching.
  Hook contoh: *"Tak nak pening mohon loan bank? ... boleh sambung bayar."* Contoh: `videos/x50snow.json`.

- **Muzik latar alternatif (`"music": "night"`):** trap/moody dalam A minor (clap half-time, 808, hi-hat bergulung, pad dan pluck). Lalai ialah house ceria.
- **Babak statistik (`"head": "stats"`, `tiles`: [LABEL, NILAI, cue]):** jubin gaya dashboard yang muncul ikut perkataan, angka dikira naik. Contoh: `videos/viosE.json`.
- **Bukan direct owner:** jangan sebut "agreement direct owner"; ganti babak agreement dengan babak statistik, dan VS guna "IC & lesen sahaja".

### Pilihan babak pembukaan (sedia ada)

| Pilihan | Kunci | Bila guna |
|---|---|---|
| Cop WAJIB ADA DEPOSIT tanpa tirai (**lalai**) | `"hook_curtain": "depan34.jpg", "curtain": false, "stamp": ["WAJIB ADA DEPOSIT", "wajib"]` | semua unit |
| Tirai + cop 1 UNIT SAHAJA | `"hook_curtain": "depan34.jpg", "stamp": ["1 UNIT SAHAJA", "sahaja"]` | unit tunggal; teks cop boleh ditukar (cth "DEPOSIT RENDAH") |
| Kad foto | `"hook_card": "depan34.jpg"` | gambar penuh dalam bingkai putih yang mendarat |
| Studio | `"studio": "depan34.jpg"` | kereta dipotong atas pentas studio |
| Studio 3 warna | `"studio_trio": [[gambar, LABEL, cue], ...]` | beberapa warna/unit sekali gus |

Idea pembukaan yang belum dibina (boleh diminta bila-bila): lampu depan menyala, kilat kamera, harga dulu, skrin telefon (chat),
kad foto berganda, koyak plastik. Contoh visual: `docs/idea_pembukaan_1.jpg` dan `docs/idea_pembukaan_2.jpg`.

Versi lama (Corolla Cross, Aruz 2021) masih boleh dirujuk.

## Struktur rasmi (ikut video X50 Jade Grey v4)

| # | Babak | Isi |
|---|---|---|
| 1 | Hook (lalai: tirai + cop; lihat pilihan di atas) | Tirai terbuka menunjukkan gambar penuh, cop dihentak bila disebut. Tulisan **SAMBUNG BAYAR / LEASE TO OWN** + tag model sejak frame 0. Suara: ayat hook yang **berbeza setiap video** (cth *"Satu unit sahaja!"*, *"Siapa cari sedan turbo?"*, *"Jangan scroll dulu!"*) + *"<Model> untuk dijual secara sambung bayar."* Tanpa bunyi pembukaan. |
| 2 | Model | nama model, warna, keadaan (cth koyak plastik) |
| 3 | Deposit | RMx dikira naik + tag **BAWAH MARKET**. Suara: *"Deposit? RMx sahaja. Ini bawah market."* |
| 4 | Bulanan | RMx + tag LOAN x TAHUN |
| 5 | Agreement (animasi) | `"head": "agreement"`: ANDA ↔ dokumen AGREEMENT ↔ OWNER (garisan tersambung, ✓, "🤝 TERUS DENGAN OWNER"), kemudian chip ✓ muncul ikut perkataan (`steps`: insurans, roadtax, plat, warranty) |
| 6 | Spesifikasi | `"head": "specs"`, 5–7 baris ✓ (hanya ciri yang ada pada unit) |
| 7 | Interior | 2–5 gambar ikut cue, tiada zoom |
| 8 | 4 Langkah Mudah (lalai) | `"head": "journey"`: semakan dokumen → tandatangan → bayar cash/transfer → bawa balik kereta. 4 langkah = langkah pertama semakan dokumen (MYKAD, LESEN, BIL ditanda ✓ + LULUS). `car_flip: true` jika kereta dalam gambar menghadap kanan |
| 9 | Penutup | `"head": "cta2"`: deposit promo, dokumen, WhatsApp 017-203 6099. **Tukar `cta.meta` kepada model kereta** (teks di bawah nombor telefon) |

Jadual 9 babak di bawah ialah susunan asas yang lama; untuk video baharu ikut struktur di atas.
Gaya lama (v1 hitam, suara Microsoft) telah dipadam. Semua video baharu
guna gaya ini secara lalai (`DEFAULT_STYLE = "v2"` dalam `tools/build.py`). Templatnya ialah `videos/contoh.json`.

## Buat video kereta baharu

1. Letak gambar dalam `../photos/NAMA/` (gambar menegak atau melintang dari telefon pun boleh).
2. Salin `videos/contoh.json` kepada `videos/NAMA.json`. Tukar `src`, nama gambar, skrip dan butiran kereta.
3. Jana dan render:
   ```bash
   cd hyperframes
   python3 tools/build.py --video NAMA
   ./hf.sh check
   ./hf.sh render --quality delivery -o renders/NAMA.mp4
   ```
   Pratonton dan edit di pelayar: `./hf.sh preview`.

Butiran yang biasanya diberi untuk setiap kereta: model, tahun, deposit, bulanan, baki loan, due date, mileage,
owner, plate, roadtax/insurans, lokasi, warranty, agreement direct owner.

## Babak (9)

| # | Babak | Gambar | Gerakan kamera | Masuk dengan |
|---|---|---|---|---|
| 1 | Hook: tawaran utama (cth DEPOSIT BAWAH RM7K) + SAMBUNG BAYAR / LEASE TO OWN + tag (cth SUV 7 SEATER). Suara buka dengan ayat hook dahulu | depan 3/4 | *reveal*: tarik ke belakang, kemudian perlahan | (frame 0 = thumbnail, tajuk sudah ada) |
| 2 | MODEL / VARIAN TAHUN | depan | naik perlahan + kilauan cahaya | whip ke kiri |
| 3 | DEPOSIT RMx (dikira naik) | belakang 3/4 | *orbit*: pusing perlahan | kilat putih |
| 4 | BULANAN RMx + tag LOAN x TAHUN x BULAN | belakang / badge | tolak masuk | whip ke atas |
| 5 | AGREEMENT / DIRECT OWNER + tag (cth ROADTAX & INSURANS / SMART WARRANTY) | stereng / sisi | gerak sisi | zoom-through |
| 6 | BUTIRAN KERETA: senarai bertanda (tahun, mileage, owner, plate, due date, lokasi) | kabin / odometer | serong perlahan | whip ke kiri |
| 7 | INTERIOR KEMAS / 7 TEMPAT DUDUK | 2–5 gambar: dashboard, baris 2, baris 3, but | **tiada zoom**; gambar meluncur masuk ikut perkataan yang disebut | cahaya hangat (*light leak*) |
| 8 | NAK VIEW KERETA? + senarai 4 perkara | belakang 3/4 | serong perlahan | gelap sekejap |
| 9 | WHATSAPP SEKARANG / SAMBUNG BAYAR BERDEPOSIT + kad 017-203 6099 | depan 3/4 | tolak masuk perlahan + kilauan | zoom-through |

- **Kamera lembut (`"zoom": "soft"`):** zoom dan gerakan dikurangkan kira-kira 1/3 supaya gambar tidak nampak terlalu dekat. Guna bersama `fit_width` untuk semua gambar luar kereta. Contoh: `videos/s70warna.json`.
- **Video statik 30 saat (`"zoom": "static"`):** gambar tidak bergerak (hanya 2% sangat perlahan), teks dan kad masih beranimasi. 4 babak: hook SAMBUNG BAYAR + model, DEPOSIT, PROSES MUDAH 1 JAM, CTA (cta2). Harga `price` yang tidak bermula "RM" (contoh "1 JAM") tidak dikira naik. Contoh: `videos/x50static.json`.
- **Video poster statik (`"poster": {...}`):** semua tulisan kekal di tempat sama sepanjang video (gaya poster: banner merah SAMBUNG BAYAR / LEASE TO OWN, PROTON X50, EXECUTIVE FACELIFT + 2026 kuning, tag warna, kotak BULANAN dan DEPOSIT, bar WhatsApp). Hanya gambar kereta bertukar (potong terus, tiada animasi teks). Babak guna `"head": []`. Suara dilajukan 1.12x (ffmpeg atempo) untuk gaya cakap lebih cepat. Contoh: `videos/x50poster.json`.
- **HUD kekal beranimasi (`"hud": {...}`) - PILIHAN TERKINI pengguna:** tajuk model + pil merah (SAMBUNG BAYAR · AGREEMENT DIRECT OWNER) dan 2 kad kecil DEPOSIT / BULANAN kekal di skrin sepanjang video; kad naik + kira naik pada 0.8s, bersinar bila disebut (`hud_pulse`: indeks kad), pil berdenyut (`hud_pill_pulse`). Tulisan saiz kecil/kemas, tidak tutup kereta. Semua isi dalam jalur y 285-1635 supaya satu render 9:16 (Reels) boleh dipotong terus ke 4:5 1080x1350 (Feed/Marketplace): `ffmpeg -vf crop=1080:1350:0:285`. Tiada nombor telefon. 10-15 saat awal guna gambar putih & silver (montage), kemudian hitam. Contoh: `videos/x50hud.json`.
- **3 saiz standard untuk setiap video HUD:** Marketplace 1:1 1080x1080 (config `*sq.json`: susun atur rapat dalam jalur y 420-1500, gambar 900px, `crop=1080:1080:0:420`), Feed FB & IG 4:5 1080x1350 (potong dari 9:16, `crop=1080:1350:0:285`), Reels & Stories 9:16 1080x1920. Susunan skrip pilihan: model untuk dijual secara sambung bayar -> deposit -> bulanan -> agreement direct owner -> "Berminat? Yang serius dan dah ada deposit, baru PM ya." Contoh: `videos/x50v2.json` + `videos/x50v2sq.json`.
- **Kereta penuh dalam bingkai:** gambar dalam `fit_width` (depan 3/4, depan, belakang 3/4) dipapar penuh lebar, bermula y 110, dengan latar kabur.
- **Harga:** angka dikira naik dari RM0 (0.9 saat) hingga angka tepat, dengan sedikit hentakan kamera bila angka mendarat.
- **Senarai bertanda:** setiap baris muncul satu demi satu dengan tanda ✓ merah. Panel ikut lebar teks, dan baris tidak terbalut. Jika lebih 5 baris, baris dirapatkan.
- **Nombor WhatsApp:** muncul bahagian demi bahagian tepat bila disebut, dengan riak pada ikon dan kilauan di hujung.
- Gerakan laju menggunakan *motion blur* Hyperframes.

## Format

- 1080×1920 (9:16), 30 fps, H.264, audio AAC, kenyaringan sekitar −14 LUFS (standard TikTok/Reels).
- Panjang sekitar 60–65 saat, ikut suara. Potongan babak jatuh pada grid ketukan 118 BPM.

## Identiti visual

- **Tulisan:** semua putih. Merah `#E2232D` hanya untuk elemen hiasan: garisan, tag, tanda ✓, bar logo.
- **Ikon WhatsApp:** hijau WhatsApp `#25D366`.
- **Fon:** Poppins ExtraBold untuk tajuk dan harga, Montserrat Bold untuk label berjarak, Poppins Bold untuk sarikata.
- **Logo:** "KL AUTO SB" di penjuru kiri atas, dengan bar merah di sebelahnya, sepanjang video.
- **Cerah:** gambar dicerahkan 7%, dan latar kabur hanya sedikit gelap. Lapisan gelap tipis di atas dan ringan di bawah. Tulisan putih bergantung pada bayangnya sendiri (drop-shadow) untuk kekal jelas.
- **Kedudukan:** tajuk di bahagian atas (y 290), dalam zon selamat TikTok/Reels.

## Sarikata

- **Kedudukan:** di bawah tengah, **di bawah kereta**, bukan di tengah gambar. Baris terakhir berakhir pada y 1540.
- **Rupa:** saiz 48 px, semua putih, latar gelap lembut mengikut setiap baris.
- **Frasa:** maksimum 5 perkataan dan 2 baris seimbang, muncul sekali gus. Pecah ikut ayat dan koma, dan tiada perkataan tinggal seorang.

## Suara

**Lalai baharu: ElevenLabs "Ashraf - Smooth, Casual and Expressive"** (voice id `NHFTLozDZneDWyQjRGAO`, model `eleven_v4`).
Jana satu klip bagi setiap babak (teks = bahagian sebutan skrip, nombor dieja penuh), simpan sebagai
`assets/audio/NAMA_el/el_<babak>.mp3`, kemudian dalam `videos/NAMA.json` letak `"voice": "elevenlabs", "voice_dir": "NAMA_el"`.
Masa sarikata dianggar daripada jeda dalam audio. Contoh: `videos/aruz2021.json`.

Sebutan tetap: nombor, harga, tahun dan nombor telefon dieja penuh dalam bahagian sebutan skrip. `X50|X-fifty`.
Skrip guna "." (bukan "!") kecuali ayat hook; elakkan "je".

## Muzik (groove, `tools/music.py`)

- House ceria dalam nada major (C, G, Am, F), 118 BPM. Disintesis sendiri, jadi bebas royalti.
- **Bahagian ikut babak:**
  - Hook: intro yang "terbuka" perlahan.
  - Model hingga butiran: drop penuh.
  - Interior: rehat tanpa kick.
  - Recap dan penutup: riser dan snare roll, kemudian drop kedua.
  - Akhir: kord penutup dengan hentakan.
- Muzik direndahkan setiap kali suara bercakap.
- **Bunyi pembukaan (semua video):** rev enjin + hentakan + shutter kamera + kilauan pada saat 0.
- **Bunyi kesan:** whoosh pada setiap potongan, hentakan pada pembukaan, *ka-ching* bila harga mendarat, *pop* pada setiap tanda ✓ dan tag, *ding* notifikasi bila nombor WhatsApp disebut, kilauan di hujung, riser sebelum penutup.

## Penutup alternatif (supaya setiap video berbeza)

- **`"head": "process"`**: langkah PROSES bernombor (`steps`: [teks, perkataan cue]); setiap langkah menyala bila disebut, garisan merah mengisi, langkah terakhir hijau. Bunyi *pop* pada setiap langkah.
- **`"head": "cta2"`**: DEPOSIT PROMO (`promo_label`, `promo_price` dikira naik + *ka-ching*), chip DOKUMEN (`docs`), kemudian kad WhatsApp.
- Hook boleh mula dengan harga bulanan, deposit, atau ciri utama (cth "SEDAN TURBO"). Contoh: `videos/s70.json`.
- Jangan sebut atau paparkan bangsa pemilik ("Owner Melayu") dalam video.

## Babak khas (pilihan)

- **Studio (`"studio": "gambar.jpg"`, lalai pada hook):** kereta sebenar dipotong (rembg, piksel kereta tidak diubah) dan diletak atas pentas studio gelap: lampu sorot, lantai berkilat, pantulan, bayang, kilauan cahaya. Kereta masuk dari kanan.
- **Animasi 3 langkah (`"head": "journey"`):** (1) pen menulis tandatangan + cop SAH, (2) CASH atau TRANSFER online + ✓ BERJAYA, (3) kereta sebenar (`car_side`) bergerak pulang ke rumah + TAHNIAH. Setiap langkah menyala ikut perkataan yang disebut; bunyi pop, ka-ching dan whoosh. Contoh: `videos/ccross.json`.

- **Hook 3 warna (`"studio_trio"`):** 3 kereta sebenar (dipotong) atas satu pentas studio, satu baris label warna yang muncul bila setiap warna disebut. Format: `[[gambar, LABEL, perkataan cue], ...]` (kiri, kanan, tengah depan). Contoh: `videos/s70warna.json`.

- **Hook kad foto (`"hook_card": "gambar.jpg"`):** gambar asal penuh (tidak dipotong) dalam bingkai putih yang jatuh dan mendarat, atas latar kabur gambar sama, dengan kilauan cahaya. `card_top`, `card_w` laras kedudukan. Pilihan jika tidak mahu studio.
- **Hook tirai + cop (`"hook_curtain": "gambar.jpg"`, `"stamp": ["1 UNIT SAHAJA", "sahaja"]`):** skrin gelap dengan garis cahaya, tirai terbuka ke kiri dan kanan menunjukkan gambar penuh, kemudian cop merah dihentak (dengan gegaran dan bunyi hentakan) tepat bila perkataan cue disebut. `stamp_top` laras kedudukan cop. Contoh: `videos/x50putih3.json`.
- **Tanpa bunyi pembukaan:** `"intro_sfx": false` dalam fail video.
- **Deposit:** tag ringkas **BAWAH MARKET**, suara *"Ini bawah market."* (tanpa sebut kereta second hand).

## Video servis (bukan iklan unit)

`videos/servis.json`: *Servis jual kereta sambung bayar (Company / Direct Buyer)*. Latar animasi (`"anim_bg": true`) dengan ilustrasi kereta garis (`anim_car`);
babak hook dan masalah guna gambar orang realistik yang dijana (watak rekaan) dengan `"photo_bg": true`. Babak khas: `bill` (bil komitmen + cop TERTUNGGAK),
`problems` (satu situasi pada satu masa, `rows_swap`), `service` (kad 01 COMPANY merah / 02 DIRECT BUYER putih), `option` (senarai ✓ berwarna aksen),
`trust` (kiraan TAHUN + tag), CTA dengan `disclaimer`. Muzik `"music": "cinema"`, kata kunci sarikata merah (`"red_kw": true`), tajuk [perkataan] merah,
CSS tambahan `"css"`. Suara dipercepat 1.12x (asal dalam `assets/audio/servis_el_asal`).

## Video yang sudah dibuat

| Video | Fail |
|---|---|
| Perodua Aruz Advance 2021 | `videos/aruz2021.json` (versi rasmi lama) |
| Perodua Aruz Advance 2019 | `videos/aruz.json` |
| Proton X50 Executive Facelift 2026 (putih) | `videos/x50.json` |
| Proton S70 Premium Facelift 2026 (merah) | `videos/s70.json` (penutup PROSES + Deposit Promo) |
| Perodua Aruz Advance 2019 (biru) | `videos/aruzbiru.json` |
| Toyota Vios G 2026 (putih) | `videos/vios.json` |
| Toyota Corolla Cross 1.8 V (putih) | `videos/ccross.json` (**versi rasmi templat**: hook studio, deposit bawah harga pasaran, 3 langkah mudah) |
| Proton X50 Executive Facelift 2026 (3 warna, syarat utama) | `videos/x50warna.json` |
| Toyota Vios 1.5 E (A) 2024 hitam | `videos/viosE.json` (muzik night, babak stats, bukan direct owner) |
| Perodua Aruz Advance (biru & silver, 2019/2020/2022) | `videos/aruz2w.json` (gambar melintang: photo_top dilaras supaya gambar rapat ~30px di bawah tulisan atas) |
| Proton S70 Premium Facelift 2026 (3 warna, kad deposit, 012-297 9744) | `videos/s70v3.json` |
| Proton S70 Premium Facelift 2026 (3 warna, syarat utama) | `videos/s70v2.json` |
| Proton X50 Executive Facelift 2026 (Jade Grey) | `videos/x50grey.json` (**versi rasmi templat**: gambar showroom, cop WAJIB ADA DEPOSIT, deposit dalam dokumen) |
| Proton X50 Executive Facelift 2026 (Snow White, tirai + cop) | `videos/x50putih3.json` |
| Proton X50 Executive Facelift 2026 (Snow White, gaya baharu) | `videos/x50putih2.json` (hook kad foto, tanpa bunyi pembukaan) |
| Proton X50 Executive Facelift 2026 (Quartz Black) | `videos/x50hitam.json` (hook "Jangan scroll dulu!", 4 langkah dengan semakan dokumen) |
| Proton S70 Premium Facelift 2026 (3 warna: merah, silver, putih) | `videos/s70warna.json` (hook 3 warna, bulanan bawah RM1,100) |
| Proton S70 Premium Facelift 2026 (silver, gaya baharu) | `videos/s70silver2.json` (hook "Siapa cari sedan turbo?", kamera lembut) |
| Proton S70 Premium Facelift 2026 (silver, lama) | `videos/s70silver.json` (hook SAMBUNG BAYAR / LEASE TO OWN di permulaan) |

### Sebutan tambahan

  | model | tulis `model|mo-del` (sebut "mo-del", bukan "modal") |
  | Nombor WhatsApp | `"cta": {"phone": "012-297 9744"}` dan dalam skrip `*012-297|kosong-satu-dua,-dua-sembilan-tujuh, *9744.|sembilan-tujuh-empat-empat.` |
  | Plate V | tulis `plate V`, sebut **"plate vi"** (`*plate *V,|vi,`); bukan "huruf vi" atau "lima" |
  | boot (but kereta) | tulis `boot`, bukan `but` |
