/* ---------------- i18n: default English, optional Turkish ---------------- */
var I = {
 tagline:['Local AI Studio for Playable Ads','Playable Reklamlar için Yerel AI Stüdyosu'], tab_gen:['Create','Üret'], tab_runs:['Studio','Stüdyo'], tab_assets:['Assets','Varlıklar'], tab_ai:['AI Art','AI Görsel'], tab_ana:['Insights','İçgörüler'], ana_sep:['Data lab · synthetic UA ▸','Veri laboratuvarı · sentetik UA ▸'], syn_ua:['<b>Synthetic data.</b> The attribution rows (impressions, installs, spend, D7 revenue) are generated for this demo or come from a CSV you upload. No real ad network or MMP is connected, so these numbers say nothing about real campaign performance.','<b>Sentetik veri.</b> Atıf satırları (gösterim, kurulum, harcama, 7. gün geliri) bu demo için üretilir ya da yüklediğin bir CSV den gelir. Gerçek bir reklam ağı ya da MMP bağlı değil, bu sayılar gerçek kampanya performansı hakkında bir şey söylemez.'], syn_sql:['<b>Mixed data.</b> <code>runs</code>, <code>variants</code> and <code>decisions</code> are real records of this studio; the Star Schema tables (<code>dim_creatives</code>, <code>dim_networks</code>, <code>fact_ad_events</code>) hold synthetic attribution data.','<b>Karışık veri.</b> <code>runs</code>, <code>variants</code> ve <code>decisions</code> bu stüdyonun gerçek kayıtları; yıldız şema tabloları (<code>dim_creatives</code>, <code>dim_networks</code>, <code>fact_ad_events</code>) sentetik atıf verisi içerir.'], tab_review:['Review →','İnceleme →'],
 new_title:['Create','Üret'], new_sub:['Pick a template, choose what should vary (hook, CTA, palette…), and get up to 30 variants, each run through the automatic checks. Or start from a brief.','Bir şablon seç, neyin değişeceğini belirle (hook, CTA, palet…); 30 varyanta kadar üretilsin, her biri otomatik kontrolden geçsin. İstersen brief ile başla.'],
 preset_l:['Start from a ready brief','Hazır brief ile başla'], fill:['Fill','Doldur'], gname_l:['Game name (fictional, max 40 chars)','Oyun adı (kurgusal, en çok 40 karakter)'], cta_l:['CTA text (max 20)','CTA metni (en çok 20)'],
 genre_l:['Genre','Tür'], aud_l:['Audience','Kitle'], tone_l:['Tone','Ton'], h_type:['Game type','Oyun türü'], mod_l:['Module (locked choice)','Modül (kilitli seçim)'],
 mech_l:['How is it played? (your own description; the system picks a fitting module)','Oyun nasıl oynanır? (kendi tarifin; sistem uygun modülü seçer)'],
 h_style:['Visual style','Görsel stil'], style_l:['Style','Stil'], vs_l:['Describe the visual style yourself (free text, no company names)','Görsel stili kendin tarif et (serbest, şirket adı yazma)'],
 h_assets:['Artist assets (optional)','Sanatçı varlıkları (isteğe bağlı)'], pack_l:['Asset pack','Varlık paketi'],
 pkhint0:['Studio artists upload and tag their own art and sounds in the "Assets" tab; the chosen pack replaces the built-in art and sound.','Firmanın sanatçıları kendi çizimlerini ve seslerini "Varlıklar" sekmesine yükleyip etiketler; seçilen paket üretimde yerleşik görsel ve sesin yerine kullanılır.'],
 pkhint1:['<b>{0}</b> ({1}): {2} images, {3} sounds. Roles present in the pack replace the built-in emoji/art/sound; missing roles fall back to the built-ins.','<b>{0}</b> ({1}): {2} görsel, {3} ses. Pakette olan roller yerleşik emoji/çizim/sesin yerine kullanılır, eksik roller yedekle doldurulur.'],
 rules_l:['Forbidden phrases (comma separated)','Yasaklı ifadeler (virgülle)'], nvar_l:['Number of variants','Varyant sayısı'], adv:['Advanced: locks and models','Gelişmiş: kilitler ve modeller'],
 adv_s:['Fields left on Auto are chosen by the orchestrator. A locked field overrides the LLM and stays fixed across variants. Picking a visual style suggests these locks; you can change them here.','Boş (Otomatik) bırakılan alanı orkestratör seçer. Kilitlediğin alan LLM seçimini ezer ve varyantlarda değişmez. Görsel stil seçimi bu kilitleri önerir; burada değiştirebilirsin.'],
 f_lang:['Language of the texts','Metinlerin dili'], store_l:['Store URL (the CTA opens it; empty = placeholder, not shippable)','Mağaza adresi (CTA bunu açar; boşsa yer tutucu, yayına uygun değil)'], usebrand:['Use my brand colours (kept unless contrast rules force a change)','Marka renklerimi kullan (kontrast kuralı zorlamadıkça korunur)'], bk_primary:['Brand: background','Marka: arka plan'], bk_accent:['Brand: accent','Marka: vurgu'], bk_cta:['Brand: button','Marka: düğme'], bk_adj:['Brand colours adjusted for readability: {0}','Marka renkleri okunabilirlik için ayarlandı: {0}'], ab_btn:['A/B package','A/B paketi'],
 f_style:['Style','Stil'], f_scene:['Scene (background)','Sahne (arka plan)'], f_font:['Font','Font'], f_char:['Character','Karakter'], f_sound:['Sound','Ses'], f_model:['Config model','Config modeli'], f_judge:['Judge model','Hakem modeli'],
 snd_on:['On','Açık'], snd_off:['Muted','Sessiz'], nojudge:['Skip the judge (fast: rule warnings only, ~3 min)','Hakemi atla (hızlı: yalnız kural uyarıları, ~3 dk)'], go:['Generate','Üret'], auto:['Auto','Otomatik'],
 what_t:['What happens next?','Ne olacak?'], what_s:['The one-command pipeline runs in the background; follow the progress on the loading screen.','Tek komutlu hat arka planda çalışır; üretim sırasında yükleme ekranından ilerlemeyi izlersin.'],
 steps:[['<b>Module:</b> yours if locked, otherwise the best fit for your description','<b>Config:</b> text, palette, difficulty, style, scene, font, character; validation and repair','<b>Gates G1–G17:</b> size, contrast, CTA, MRAID, touch','<b>Variants:</b> palette, CTA, hook, difficulty, style, scene, character A/B','<b>Warnings:</b> forbidden-phrase rule + hook–game judge (a warning, not a decision)','<b>Report and human sign-off:</b> Accept / Revise / Reject'],
  ['<b>Modül:</b> kilitlediysen o, yoksa tarifine uygun olan','<b>Config yazımı:</b> metin, palet, zorluk, stil, sahne, font, karakter; doğrulama ve onarım','<b>Kapılar G1–G17:</b> boyut, kontrast, CTA, MRAID, dokunmatik','<b>Varyantlar:</b> palet, CTA, hook, zorluk, stil, sahne, karakter A/B','<b>Uyarılar:</b> yasaklı ifade kuralı + hook–oyun hakemi (uyarı, karar değil)','<b>Rapor ve insan onayı:</b> Kabul / Revize / Ret']],
 h_sum:['Your selections','Seçimlerin özeti'], h_notes:['Notes','Notlar'], notes:['One production runs at a time; the rest wait in the queue. Don\'t type company or character names: the visual language is described with words. To add a new game type see <code>docs/ADDING_A_MODULE.md</code>.','Aynı anda tek üretim çalışır, diğerleri sırada bekler. Şirket adı ya da karakteri yazma: görsel dil kelimelerle tarif edilir. Yeni oyun türü eklemek için <code>docs/ADDING_A_MODULE.md</code>.'],
 jobs_t:['Jobs','İşler'], jobs_s:['Running and queued productions.','Çalışan ve sıradaki üretimler.'], runs_t:['Productions','Üretimler'], runs_s:['Open a production to review its variants, approve the ones you want and export them for the ad networks.','Bir üretimi aç; varyantlarını incele, istediklerini onayla ve reklam ağları için indir.'],
 packs_t:['Asset packs','Varlık paketleri'], packs_s:['The studio\'s artists upload their own art and sounds here.','Firmanın sanatçıları kendi çizim ve seslerini buraya yükler.'], newpack:['+ New pack','+ Yeni paket'],
 np_name_l:['Pack name','Paket adı'], np_owner_l:['Company / artist','Firma / sanatçı'], np_note_l:['Note (optional)','Not (isteğe bağlı)'], np_rights:['I have the right to use these assets in ads and I allow their use.','Bu varlıkları reklamda kullanma hakkına sahibim ve kullanılmasına izin veriyorum.'], np_create:['Create pack','Paketi oluştur'],
 pick_pack:['Pick a pack or create a new one.','Bir paket seç ya da yeni paket oluştur.'], no_pack:['No packs yet.','Henüz paket yok.'], none_pack:['None (built-in art and sound)','Yok (yerleşik görsel ve ses)'], imgs:['images','görsel'], snds:['sounds','ses'],
 describe_own:['✎ Describe it yourself (the system picks the module)','✎ Kendin tarif et (sistem modülü seçer)'], plugin:['plugin','eklenti'], own_style:['✎ Describe it yourself','✎ Kendin tarif et'],
 modhint0:['The system picks a module from your description. You can also lock a module from the list above.','Tarifine göre sistem modülü seçer. İstersen yukarıdaki listeden bir modülü kilitleyebilirsin.'], modhint1:['<b>{0}</b> locked: {1}','<b>{0}</b> kilitli: {1}'],
 vs0:['Write your own description; the system picks style, scene, font and character from it.','Kendi tarifini yaz; sistem stil, sahne, font ve karakteri ona göre seçer.'], vs1:['Style words: <i>{0}</i> · suggested locks are in the Advanced section.','Stil kelimeleri: <i>{0}</i> · önerilen kilitler Gelişmiş bölümünde.'],
 l_module:['module','modül'], l_style:['style','stil'], l_scene:['scene','sahne'], l_font:['font','font'], l_char:['character','karakter'], l_muted:['muted','sessiz'], l_pack:['pack','paket'], nolocks:['no locks: the orchestrator chooses','kilit yok: orkestratör seçer'],
 est:['Estimated time: {0}–{1} min (local models)','Tahmini süre: {0}–{1} dk (yerel modellerle)'], error:['Error','Hata'],
 th_title:['Write a theme, get an ad','Temayı yaz, reklam çıksın'], th_sub:['Local models draw the art, build Cannon Smash variants and run the gates. Takes several minutes; you approve the result.','Yerel modeller çizimleri üretir, Cannon Smash varyantlarını kurar ve kapılardan geçirir. Birkaç dakika sürer; sonucu sen onaylarsın.'],
 th_ph:['e.g. pirate island at sunset','örn. gün batımında korsan adası'], th_go:['Make the ad','Reklamı üret'], th_short:['Write at least 3 characters.','En az 3 karakter yaz.'],
 st_theme:['plan','plan'], st_art:['art','çizim'], st_pack:['pack','paket'], st_critic:['critic','eleştirmen'], st_repair:['repair','onarım'],
 st_module:['module','modül'], st_config:['config','config'], st_gates:['gates','kapılar'], st_variants:['variants','varyantlar'], st_warn:['warnings','uyarılar'], st_report:['report','rapor'],
 tips:[['<b>Gates G1–G17</b> check size, contrast, CTA and touch behaviour; a variant that fails never ships.','<b>The judge is only a warning.</b> It flags a hook that does not match the game; you decide.','<b>Variants</b> are built as A/B over palette, CTA, hook, difficulty, style, scene and character.','<b>Forbidden phrases</b> are checked strictly by word match.','<b>Sound</b> is synthesized with Web Audio; if the artist pack has sounds, those are used instead.','<b>The same config gives the same game:</b> seeded generation makes results replayable.','<b>Artist assets</b> replace the built-in emoji and art for the roles the chosen pack contains.','<b>Error repair:</b> if a config is rejected the error is fed back to the model and retried.'],
  ['<b>Kapılar G1–G17</b> boyutu, kontrastı, CTA\'yı ve dokunmatik davranışı denetler; geçmeyen varyant yayınlanmaz.','<b>Hakem yalnızca uyarıdır.</b> Hook ile oyunun uyuşmadığını işaretler, kararı sen verirsin.','<b>Varyantlar</b> palet, CTA, hook, zorluk, stil, sahne ve karakter üzerinden A/B olarak üretilir.','<b>Yasaklı ifadeler</b> kelime eşleşmesiyle kesin olarak kontrol edilir.','<b>Ses</b> Web Audio ile sentezlenir; sanatçı paketinde ses varsa onun sesi kullanılır.','<b>Aynı config aynı oyunu verir:</b> tohumlu üretim sayesinde sonuçlar tekrar oynatılabilir.','<b>Sanatçı varlıkları</b> seçili pakette olan rollerde yerleşik emoji ve çizimin yerine geçer.','<b>Hata onarımı:</b> config reddedilirse hata mesajı modele geri verilir ve yeniden denenir.']],
 ld_title:['Building your game…','Oyunun üretiliyor…'], ld_variants:['variants','varyant'], ld_bg:['Continue in background','Arka planda devam et'], cancel:['Cancel','İptal'], queued:['Queued: #{0} (starts when the previous production ends)','Sırada: #{0} (önceki üretim bitince başlar)'],
 ready:['Ready!','Hazır!'], built:['{0} is ready','{0} üretildi'], readytip:['You can preview it, open it for human sign-off, or read the report.','Önizleyebilir, insan onayına açabilir ya da raporu okuyabilirsin.'],
 preview:['Preview','Önizle'], review:['Review','İncele'], report:['Report','Rapor'], newgen:['New production','Yeni üretim'], delrun:['Delete','Sil'], dev_pp:['Phone ↕','Telefon ↕'], dev_pl:['Phone ↔','Telefon ↔'], dev_tp:['Tablet ↕','Tablet ↕'], dev_tl:['Tablet ↔','Tablet ↔'], nogates:['This run stopped at the gates ({0}); showing its main game, which did not pass.','Bu üretim kapılarda durdu ({0}); geçemeyen ana oyun gösteriliyor.'], nogame:['No playable was produced for this run.','Bu üretim için oyun üretilemedi.'], confirm_run:['Delete this production? It is moved to the trash folder (runs/_trash), not erased.','Bu üretim silinsin mi? Kalıcı silinmez, runs/_trash klasörüne taşınır.'], cancelled:['Cancelled','İptal edildi'], failed:['Production failed','Üretim başarısız'],
 failtip:['See the log in the "Runs" tab for details. You can change the brief and try again.','Ayrıntı için "Üretimler" sekmesindeki günlüğe bak. Brief\'i değiştirip tekrar deneyebilirsin.'], back:['Back to form','Forma dön'], seelog:['View log','Günlüğü gör'],
 confirm_cancel:['Cancel this production?','Bu üretim iptal edilsin mi?'], ollama_ok:['Ollama running','Ollama çalışıyor'], ollama_off:['Ollama off','Ollama kapalı'], missing:['missing','yok'], running:['production running','üretim çalışıyor'], idle:['idle','boşta'], queuedn:['{0} queued','{0} sırada'], noserver:['server unreachable','sunucuya ulaşılamıyor'],
 s_queued:['queued','sırada'], s_running:['running','çalışıyor'], s_done:['done','bitti'], s_failed:['failed','hata'], s_cancelled:['cancelled','iptal'], s_interrupted:['interrupted','kesildi'], sec:['s','sn'],
 nojobs:['No jobs yet. Start one from the "Create" tab.','Henüz iş yok. "Üret" sekmesinden başlat.'], noruns:['No productions yet.','Henüz üretim yok.'],
 passed:['{2} of {1} reviewed','{1} varyanttan {2} tanesi incelendi'], gatesok:['gates ✓','kapı ✓'], mode_tpl:['From a template','Şablondan'], mode_brief:['From a brief','Brief\'ten'],
 tpl_intro:['Pick a template that fits the game, set a few fields, choose what should change, and get many variants checked by the gates. No brief and no local model needed.','Oyuna uyan bir şablon seç, birkaç alan doldur, nelerin değişeceğini seç; kapılardan geçmiş çok sayıda varyant al. Brief ve yerel model gerekmez.'],
 tpl_pick:['1. Template','1. Şablon'], tpl_base:['2. Base settings','2. Temel ayarlar'], tpl_title:['Title','Başlık'], tpl_hook:['Hook','Hook'], tpl_win:['Win text','Kazanma metni'],
 tpl_matrix:['3. What should change','3. Neler değişsin'], tpl_matrix_s:['Each axis you switch on multiplies the variants (for example 3 hooks x 2 CTAs x 3 palettes = 18). The base settings above are always variant v00.','Açtığın her eksen varyant sayısını çarpar (örnek: 3 hook x 2 CTA x 3 palet = 18). Yukarıdaki temel ayarlar her zaman v00 olur.'],
 tpl_vary:['Vary','Değiştir'], tpl_builtin:['Use built-in set','Hazır seti kullan'], tpl_lines:['One value per line','Her satıra bir değer'],
 appr_btn:['Export approved ({0})','Onaylıları indir ({0})'], appr_tip:['One zip: every approved variant for all six ad networks, with a report','Tek zip: onaylanan her varyant, altı reklam ağı için, raporla birlikte'], appr_none:['Approve at least one variant first','Önce en az bir varyantı onayla'],
 tplbk:['Use brand colours (the palette axis is switched off while this is on)','Marka renklerini kullan (açıkken palet ekseni kapanır)'], tplbk_ok:['Colours pass the contrast rules unchanged.','Renkler kontrast kurallarını olduğu gibi geçiyor.'], tplbk_adj:['Adjusted to keep text and button readable: {0}','Okunabilirlik için ayarlandı: {0}'],
 how1:['Pick a template that fits the game','Oyuna uyan bir şablon seç'], how2:['Choose what should vary','Neyin değişeceğini seç'], how3:['Review and export in Studio','Studio\'da incele ve dışa aktar'],
 es_runs_t:['No productions yet','Henüz üretim yok'], es_runs_h:['Pick a template on the Create tab to make your first set of variants.','İlk varyant setini üretmek için Create sekmesinde bir şablon seç.'], run_search:['Search productions…','Üretimlerde ara…'], es_runs_s:['Load a sample project','Örnek proje yükle'], es_sample_err:['Could not start the sample project','Örnek proje başlatılamadı'], es_runs_a:['Go to Create','Create\'e git'], es_pack_t:['No pack selected','Paket seçilmedi'], es_pack_h:['Pick a pack on the left, or create one to add art and sound.','Soldan bir paket seç ya da görsel ve ses eklemek için yeni bir paket oluştur.'], es_assets_t:['This pack is empty','Bu paket boş'], es_assets_h:['Drop images, sounds or .glb models above, or generate art with the local model.','Yukarıya görsel, ses ya da .glb modeli bırak; ya da yerel modelle görsel üret.'], es_aipack_t:['Choose a pack first','Önce bir paket seç'], es_aipack_h:['Generated sprites are saved into a pack. Pick one above or create a new one.','Üretilen görseller bir pakete kaydedilir. Yukarıdan seç ya da yenisini oluştur.'], es_q_t:['The queue is empty','Kuyruk boş'], es_q_h:['Describe something above, or start from a preset.','Yukarıda bir şey tarif et ya da hazır bir ayarla başla.'], es_err_t:['Could not load this','Yüklenemedi'], es_err_h:['The studio server did not answer. Check that it is running, then try again.','Stüdyo sunucusu yanıt vermedi. Çalıştığından emin ol, sonra tekrar dene.'], es_retry:['Try again','Tekrar dene'], ana_h_judge:['Vision judge vs. human agreement','Görsel yargıç ve insan uyumu'], ana_p_judge:['Confusion matrix and metrics, computed in SQL over <code>decisions.jsonl</code>.','<code>decisions.jsonl</code> üzerinde SQL ile hesaplanan karışıklık matrisi ve metrikler.'],
 ana_h_mod:['Module performance','Modül performansı'], ana_p_mod:['Per game module: runs, variants, gate pass rate and human accepts.','Oyun modülü başına üretim, varyant, kapı geçme oranı ve insan kabulleri.'],
 ana_h_axis:['A/B axis performance','A/B eksen performansı'], ana_p_axis:['Gate pass rate and human acceptance rate per variation axis.','Her varyasyon ekseni için kapı geçme ve insan kabul oranı.'],
 ana_h_gates:['Top failing gates','En çok hata veren kapılar'], ana_p_gates:['The gates that fail most often across all variants.','Tüm varyantlarda en sık kalan kapılar.'],
 ana_t_over:['Overview & judge','Genel bakış ve yargıç'], ana_t_rl:['RL simulator (4 games)','RL simülatörü (4 oyun)'],
 ai_enh:['Enhance','Geliştir'], ai_p_royal:['Match-3 Royal (4 tiles + background)','Match-3 Royal (4 taş + arka plan)'], ai_p_boost:['Match-3 boosters (4)','Match-3 güçlendiriciler (4)'], ai_p_mascot:['Reactive mascot (3 moods)','Tepki veren maskot (3 ruh hali)'], ai_p_dungeon:['Dungeon rescue pack','Zindan kurtarma paketi'], ai_p_bakery:['Cozy bakery merge (6)','Rahat fırın birleştirme (6)'],
 rw_hard:['Difficulty','Zorluk'], rw_hard_one:['Measure','Ölç'], rw_hard_all:['Measure all','Hepsini ölç'], rw_hard_none:['Not measured yet','Henüz ölçülmedi'], rw_hard_busy:['Bots are playing…','Botlar oynuyor…'],
 rw_hard_nums:['Casual player wins {0}% · careful player {1} · about {2} s · {3} moves','Acemi oyuncu %{0} kazanıyor · dikkatli oyuncu {1} · yaklaşık {2} sn · {3} hamle'], rw_hard_wins:['wins','kazanıyor'], rw_hard_loses:['loses','kaybediyor'],
 band_too_easy:['Too Easy','Çok kolay'], band_too_hard:['Too Hard','Çok zor'], band_too_long:['Too Long','Çok uzun'], band_balanced:['Balanced','Dengeli'], band_sweet_spot:['Sweet Spot','İdeal nokta'],
 rw_keys:['<kbd>J</kbd> <kbd>K</kbd> move · <kbd>A</kbd> approve · <kbd>R</kbd> reject · <kbd>E</kbd> edit','<kbd>J</kbd> <kbd>K</kbd> gezin · <kbd>A</kbd> onayla · <kbd>R</kbd> reddet · <kbd>E</kbd> düzenle'], rw_openrun:['Open <svg class="ic"><use href="#i-arrow"/></svg>','Aç <svg class="ic"><use href="#i-arrow"/></svg>'], rw_unsaved:['You have unsaved changes. Leave without saving?','Kaydedilmemiş değişiklikler var. Kaydetmeden çıkılsın mı?'], rw_editback:['← Variants','← Varyantlar'], rw_editing:['Editing {0}','{0} düzenleniyor'], rw_back:['← Studio','← Stüdyo'], rw_cmp:['A/B Compare','A/B Karşılaştır'], rw_video:['Video ad (MP4)','Video Reklam (MP4)'], rw_report:['QA report','QA Raporu'], rw_f_all:['All','Hepsi'], rw_f_pass:['Passed','Geçenler'], rw_f_fail:['Failed','Kalanlar'], rw_f_unch:['Not checked','Denetlenmeyen'], rw_f_app:['Approved','Onaylananlar'], rw_f_und:['Undecided','Karar bekleyen'], rw_passed:['{0} of {1} passed the gates','{1} varyantın {0} tanesi kapıdan geçti'], rw_expn:['Export approved ({0})','Onaylıları indir ({0})'], rw_base:['The base variant','Taban varyant'], rw_diff:['Differs from the base','Tabandan farkı'], rw_gates:['Gate checks','Kapı kontrolleri'], rw_decision:['Decision','Karar'], rw_open:['Open playable','Oyunu aç'], rw_edit:['Edit this variant','Bu varyantı düzenle'], rw_g_ok:['Passed','Geçti'], rw_g_fail:['Failed: {0}','Kaldı: {0}'], rw_g_none:['Not checked','Denetlenmedi'], rw_dec_a:['Approved','Onaylandı'], rw_dec_r:['Rejected','Reddedildi'], rw_dec_w:['Waiting for you','Senin kararını bekliyor'], rw_dec_o:['Revision requested','Revizyon istendi'], rw_empty:['No variants match this filter.','Bu filtreye uyan varyant yok.'], rw_approve:['Approve {0}','{0} onayla'], rw_reject:['Reject {0}','{0} reddet'], rw_missing:['Could not open this production.','Bu üretim açılamadı.'],
 tpl_plan:['{0} variant(s) · about {1} min of gate checks','{0} varyant · kapı kontrolü yaklaşık {1} dk'], tpl_plan_ng:['{0} variant(s) · no gate checks (preview only)','{0} varyant · kapı kontrolü yok (yalnız önizleme)'], tpl_plan_skip:[' · {0} combinations skipped (rules reject them)',' · {0} kombinasyon atlandı (kurallar reddediyor)'],
 tpl_go:['Generate variants','Varyantları üret'], tpl_nogates:['Skip gate checks (faster, variants are marked "not checked")','Kapı kontrolünü atla (daha hızlı, varyantlar "denetlenmedi" işaretlenir)'], tpl_none:['Pick a template first.','Önce bir şablon seç.'],
 ax_hook:['Hook','Hook'], ax_cta:['CTA text','CTA metni'], ax_palette:['Palette','Palet'], ax_style:['Style','Stil'], ax_scene:['Scene','Sahne'], ax_character:['Character','Karakter'], ax_difficulty:['Difficulty (scale)','Zorluk (ölçek)'],
 gatesok:['gates ✓','kapı ✓'], tryex:['Try an example','Örnekle dene'], tryex_s:['Fills the selected ready brief; then press Generate.','Seçili hazır brief\'i doldurur; sonra Üret\'e bas.'], aiwarn_off:['Ollama is not running, so a production would fail. Start it (command: ollama serve) and this message goes away.','Ollama çalışmıyor, üretim başarısız olur. Başlat (komut: ollama serve); bu uyarı kendiliğinden kaybolur.'], aiwarn_miss:['Models missing: {0}. Install them with ollama pull, or the production may fail.','Eksik modeller: {0}. ollama pull ile kur, yoksa üretim başarısız olabilir.'], fixbadge:['{0} to fix','{0} düzeltilecek'], fixbadge_tip:['Open the pack and use Fix Assets','Paketi aç ve Fix Assets kullan'], ana_read:['How to read this:','Nasıl okunur:'], ana_few:['Only {0} human decisions so far: the rates are indicative, not conclusive.','Şimdilik yalnızca {0} insan kararı var: oranlar yön gösterir, kesin sonuç değildir.'], ana_recall:['The judge catches only {0}% of the variants a human did not accept, so weak variants still need human review.','Hakem, insanın kabul etmediği varyantların yalnızca %{0}\'ini yakalıyor; zayıf varyantlar için insan onayı şart.'], ana_gap:['Automatic gates pass {0}% but humans accept {1}%: passing the gates does not mean a variant is good.','Otomatik kapılar %{0} geçiriyor ama insanlar %{1} kabul ediyor: kapıdan geçmek iyi olduğu anlamına gelmez.'], hidefail:['Hide failed','Başarısızları gizle'], hidedemo:['Hide demos & tests','Demo ve testleri gizle'], gatesfail:['gates ✗','kapı ✗'], nodec:['Awaiting your review','İncelemeni bekliyor'], pendrev:[' · {0} revisions waiting',' · {0} revizyon bekliyor'], notprep:[' · warnings not prepared',' · uyarılar hazırlanmadı'], loadbrief:['Load brief','Brief\'i yükle'],
 briefloaded:['Brief loaded into the form; edit it and generate again.','Brief forma yüklendi; değiştirip yeniden üretebilirsin.'], nobrief:['No brief found for this run.','Bu run için brief bulunamadı.'], axis:['Changed axis: ','Değişen eksen: '], mainvar:['Main variant','Ana varyant'], norep:['No report.','Rapor yok.'],
 delpack:['Delete pack','Paketi sil'], rights_ok:['rights declared','haklar beyanı yapıldı'], budget:['The ad is a single HTML file, so pack size is limited: {0} / {1} KB','Reklam tek dosya HTML olduğu için paket boyutu sınırlı: {0} / {1} KB'],
 dropt:['<b>Drag files here</b> or click<br><small>PNG, JPEG, WebP, GIF · MP3, OGG, WAV, M4A (max {0} KB) · .glb 3D models. Give each file a role.</small>','<b>Dosyaları buraya sürükle</b> ya da tıkla<br><small>PNG, JPEG, WebP, GIF · MP3, OGG, WAV, M4A (en çok {0} KB) · .glb 3D modeller. Her dosyaya bir rol ver.</small>'],
 roles:['Roles','Roller'], as_add:['1. Add files','1. Dosya ekle'], as_list:['2. Pack contents ({0})','2. Paket içeriği ({0})'], ai_style_t:['3. Style','3. Stil'], ai_q4:['4. Queue','4. Kuyruk'],
 rh_character:['Mascot / player. Tags: idle, happy, sad, wow','Maskot / oyuncu. Etiket: idle, happy, sad, wow'], rh_item:['Collected / hit object (coin, star)','Toplanan / vurulan nesne (altın, yıldız)'], rh_hazard:['Object to avoid (bomb)','Kaçınılan nesne (bomba)'], rh_obstacle:['Runner obstacle','Runner engeli'], rh_tile:['Card / tile / piece face','Kart / taş / parça yüzü'], rh_booster:['Power-up (tags: row, col, bomb, color)','Güçlendirici (row, col, bomb, color)'], rh_background:['Background image','Arka plan resmi'], rh_logo:['Brand logo (end screen)','Firma logosu (kutlama ekranı)'], rh_none:['Inactive (kept in the pack, not embedded)','Pasif (pakette kalır, oyuna gömülmez)'], noassets:['No assets in this pack yet.','Bu pakette henüz varlık yok.'], tags_ph:['tags (comma separated)','etiketler (virgülle)'], name_ph:['name (e.g. Fox)','ad (örn. Tilki)'], del:['Delete','Sil'],
 confirm_asset:['Delete this asset?','Bu varlık silinsin mi?'], confirm_pack:['Delete the pack and all its assets?','Paket ve içindeki tüm varlıklar silinsin mi?'], packdel:['Pack deleted.','Paket silindi.'], upload:['Upload','Yükle'], uploaded:['uploaded','yüklendi'], tags_s:['tags','etiketler'], name_s:['name','ad'],
 ag_title:['Generate with local AI (FLUX.2)','Yerel AI ile varlık üret (FLUX.2)'], ag_style:['Style','Stil'], ag_bg:['Contrast check hex (optional)','Kontrast kontrol rengi (isteğe bağlı)'], ag_lines:['One item per line: role = prompt (e.g. tile:0 = ruby heart gem, character:idle = friendly fox mascot, background = sunlit meadow)','Her satıra bir varlık: rol = açıklama (örn. tile:0 = ruby heart gem, character:idle = friendly fox mascot, background = sunlit meadow)'], ag_btn:['Generate into pack','Pakete üret'], ag_preset:['Fill 4-tile sample','4 taş örneği doldur'], ag_ready:['Local mflux ready','Yerel mflux hazır'], ag_missing:['Local mflux not installed','Yerel mflux kurulu değil'], ag_queued:['Queued AI asset job…','AI varlık üretimi kuyruğa alındı…'], ag_done:['Done! Assets imported.','Tamamlandı! Varlıklar pakete eklendi.'],
 ai_t:['Local AI Asset Studio (FLUX.2)','Yerel AI Varlık Stüdyosu (FLUX.2)'], ai_s:['Generate any 2D game sprite, reactive mascot, booster, or scene locally — zero cloud calls.','İstediğin 2D oyun taşını, tepki veren maskotu, booster veya sahneyi tamamen yerelde üret — 0 bulut çağrısı.'],
 ai_pack_l:['1. Target pack','1. Hedef paket'], ai_newpack:['+ New pack','+ Yeni Paket'], ai_add_t:['2. What to generate','2. Ne üretilecek'],
 ai_role_l:['Role','Rol'], ai_tag_l:['Tag / Mood (optional)','Etiket / İfade (isteğe bağlı)'], ai_prompt_l:['Describe what to generate (English recommended)','Ne üretmek istediğini yaz (İngilizce önerilir)'],
 ai_add_btn:['+ Add to queue','+ Kuyruğa Ekle'], ai_presets_l:['Or start from a 1-click hyper-casual preset:','Ya da tek tıkla hazır hyper-casual seti ekle:'],
 ai_queue_l:['Generation Queue','Üretim Kuyruğu'], ai_clear:['Clear','Temizle'], ai_gen_btn:['Generate with Local AI','Yerel AI ile Üret'],
 ai_gal_t:['Pack Preview Gallery','Paket Önizleme Galerisi'], ai_gal_s:['Generated assets appear here automatically.','Üretilen varlıklar burada otomatik görünür.'],
 ai_use_btn:['Use in Create →','Üret\'te Kullan →'], ai_open_btn:['Open in Assets','Varlıklarda Aç'],
 ai_empty_q:['Queue is empty. Type any prompt above or pick a preset.','Kuyruk boş. Yukarıdan istediğini yaz ya da hazır bir set seç.'],
 ai_no_pack:['Select or create a target pack first.','Önce hedef bir paket seç veya oluştur.'],
 gen_ai_art:['Auto-generate custom 2D AI art for this brief (local FLUX.2)','Bu brief için özel 2D AI varlıkları otomatik üret (yerel FLUX.2)'],
 am_bi_t:['Built-in Art','Yerleşik Çizim'], am_bi_s:['Fast · built-in vectors & icons','Hızlı · yerleşik vektör ve ikonlar'],
 am_pk_t:['Existing Pack','Hazır Paket'], am_pk_s:['Use a saved AI or artist pack','Kayıtlı AI veya sanatçı paketi kullan'],
 am_ai_t:['Generate with Local AI','Yerel AI ile Üret'], am_ai_s:['Custom 2D art for this brief (FLUX.2)','Bu brief\'e özel 2D çizim üret (FLUX.2)'],
 ai_plan_t:['What local FLUX.2 will generate for this brief:','Yerel FLUX.2 bu brief için şunları üretecek:'],
 ai_plan_custom:['Customize prompts in AI Studio →','AI Studio\'da özelleştir →'],
 ai_plan_body:['<ul><li>4 themed 2D game tiles / items matched to your brief</li><li>Reactive 2D mascot (idle, happy, sad expressions)</li><li>Full 2D background scene — automatically saved as a new pack (+3–4 min)</li></ul>','<ul><li>Brief\'ine uygun 4 adet özel 2D oyun taşı / öğesi</li><li>Oyuna tepki veren 2D maskot (idle, happy, sad ifadeleri)</li><li>Tam ekran 2D arka plan sahnesi — otomatik yeni paket olarak kaydedilir (+3–4 dk)</li></ul>'],
 go_ai:['Generate Playable + AI Art','Oyunu + AI Görselleri Üret']
};
var LANG = 'en';
try { var q = /[?&]lang=(en|tr)/.exec(location.search); LANG = q ? q[1] : (localStorage.getItem('pas_lang') || 'en'); } catch(e){}
function t(k){ var e = I[k]; if(!e){ return k; } var s = e[LANG === 'tr' ? 1 : 0], a = Array.prototype.slice.call(arguments, 1); return typeof s === 'string' ? s.replace(/\{(\d+)\}/g, function(m, i){ return a[+i] == null ? '' : a[+i]; }) : s; }
function setLang(l){ LANG = l; try { localStorage.setItem('pas_lang', l); } catch(e){} applyLang(); }
function applyLang(){
  document.documentElement.lang = LANG; $('l-en').classList.toggle('on', LANG === 'en'); $('l-tr').classList.toggle('on', LANG === 'tr');
  document.querySelectorAll('[data-ph]').forEach(function(el){ el.placeholder = t(el.getAttribute('data-ph')); });
  document.querySelectorAll('[data-i]').forEach(function(el){ var v = t(el.getAttribute('data-i')); if(el.getAttribute('data-h')){ el.innerHTML = v; } else { el.textContent = v; } });
  $('steps').innerHTML = t('steps').map(function(x){ return '<li>' + x + '</li>'; }).join('');
  var so = $('sound').options; so[0].textContent = t('snd_on'); so[1].textContent = t('snd_off');
  if(OPT){ fillOptions(); } if(window.fillPresets){ var pi = $('preset').value; fillPresets(); $('preset').value = pi; } onPack(); est(); status(); if(!CUR_PACK && $('packView')){ $('packView').innerHTML = emptyState('layers', t('es_pack_t'), t('es_pack_h')); }
  tplRelabel(); if($('p-run').style.display !== 'none' && RW.data){ rwDraw(true); } if($('p-ana').style.display !== 'none'){ loadAnalytics(); }
  if($('p-runs').style.display !== 'none'){ refresh(); } if($('p-assets').style.display !== 'none'){ loadPacks(); }
}
var OPT = null, TIMER = null, OFFS = {}, JOBLOG = {}, FINAL = {}, PACKS = [], CUR_PACK = null, LOAD = null, ROLES = null, STAGED = [];
function $(id){return document.getElementById(id)}
/* Empty and failed states: an icon, one line of what happened, one line of what to do, and the action when there is one. */
function howHide(){ try{ localStorage.setItem('pas_how', '0'); }catch(e){} $('how').style.display = 'none'; }
function howShow(){ var on = true; try{ on = localStorage.getItem('pas_how') !== '0'; }catch(e){} $('how').style.display = on ? '' : 'none'; }
document.addEventListener('DOMContentLoaded', howShow);
/* Strings that live inside JS-built markup: pick by language without a dictionary key. */
function L(en, tr){ return LANG === 'tr' ? tr : en; }
function emptyState(icon, title, hint, actLabel, actJs, act2Label, act2Js){
  return '<div class="empty-card" style="grid-column:1/-1"><div class="empty-ic"><svg class="ic"><use href="#i-' + icon + '"/></svg></div><b>' + esc(title) + '</b>' + (hint ? '<p>' + esc(hint) + '</p>' : '') + (actLabel ? '<button class="sec sm" onclick="' + actJs + '">' + esc(actLabel) + '</button>' : '') + (act2Label ? ' <button class="sec sm" onclick="' + act2Js + '">' + esc(act2Label) + '</button>' : '') + '</div>';
}
function errorState(retryJs){ var e = emptyState('alert', t('es_err_t'), t('es_err_h'), t('es_retry'), retryJs); return e.replace('empty-ic', 'empty-ic bad'); }
function esc(s){return String(s == null ? '' : s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
/* GET requests are retried twice on a network failure (a reload or a busy server resets connections); POSTs never, they are not safe to repeat. */
function api(p, o){
  var n = 0, get = !(o && o.method && o.method !== 'GET');
  function go(){ return fetch(p, o).then(function(r){ return r.json(); }).catch(function(e){ if(get && n++ < 2){ return new Promise(function(ok){ setTimeout(ok, 350 * n); }).then(go); } throw e; }); }
  return go();
}
/* A request cut off by a reload or navigation is not an error worth reporting. */
window.addEventListener('unhandledrejection', function(e){ var m = String((e.reason && e.reason.message) || e.reason || ''); if(/Failed to fetch|NetworkError|Load failed|aborted/i.test(m)){ e.preventDefault(); } });
function tab(x){ if(!rwGuard()){ return; } rwLeave(); if($('p-run')){ $('p-run').style.display = 'none'; } ['gen','runs','assets','ai','ana'].forEach(function(y){ $('p-'+y).style.display = y === x ? '' : 'none'; $('t-'+y).classList.toggle('on', y === x); if(y === x){ $('t-'+y).setAttribute('aria-current', 'page'); } else { $('t-'+y).removeAttribute('aria-current'); } }); if(x === 'runs'){ skel(); refresh(); } if(x === 'assets'){ loadPacks(); } if(x === 'ai'){ initAiTab(); } if(x === 'ana'){ loadAnalytics(); } location.hash = x; }
function skel(){ if(!$('jobs').innerHTML){ $('jobs').innerHTML = '<div class="skel"></div>'; } if(!$('runs').innerHTML){ $('runs').innerHTML = '<div class="skel"></div><div class="skel"></div><div class="skel"></div>'; } }
function mlabel(m){ return LANG === 'tr' ? m.label : (m.label_en || m.label); }
function fillSel(id, vals, keep){ var cur = $(id).value; $(id).innerHTML = '<option value="">' + t('auto') + '</option>' + vals.map(function(v){ return '<option value="' + v + '">' + v + '</option>'; }).join(''); $(id).value = keep ? cur : ''; $(id).onchange = locks; }
function fillOptions(){
  var o = OPT, cm = $('module').value || (o.module[0] && o.module[0].id) || '', cs = $('vstyle').value;
  $('module').innerHTML = o.module.map(function(m){ return '<option value="' + m.id + '">' + esc(mlabel(m)) + (m.builtin ? '' : ' (' + t('plugin') + ')') + '</option>'; }).join(''); $('module').value = cm;
  $('mgrid').innerHTML = o.module.map(function(m){ return '<button type="button" data-m="' + m.id + '" onclick="pickMod(\'' + m.id + '\')">' + esc(mlabel(m)) + '</button>'; }).join('');
  $('vstyle').innerHTML = '<option value="">' + t('own_style') + '</option>' + o.visual_styles.map(function(v){ return '<option value="' + v.id + '">' + esc(LANG === 'tr' ? v.label : (v.label_en || v.label)) + '</option>'; }).join(''); $('vstyle').value = cs;
  fillSel('preferred_style', o.style, true); fillSel('preferred_scene', o.scene, true); fillSel('preferred_font', o.font, true); fillSel('preferred_character', o.character, true); onModule(true);
}
function pickMod(id){ $('module').value = id; onModule(); }
/* ---------------- initialization ---------------- */
function applyTheme(dark){
  document.documentElement.classList.toggle('dark', !!dark);
  var b = $('themeBtn'); if(b){ b.innerHTML = dark ? '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>' : '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'; }
}
function toggleTheme(){
  var next = !document.documentElement.classList.contains('dark');
  try{ localStorage.setItem('studio_theme', next ? 'dark' : 'light'); }catch(e){}
  applyTheme(next);
}
function init(){
  var savedT = ''; try{ savedT = localStorage.getItem('studio_theme') || ''; }catch(e){}
  applyTheme(savedT ? savedT === 'dark' : (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches));
  applyLang(); $('packView').innerHTML = emptyState('layers', t('es_pack_t'), t('es_pack_h'));
  api('/api/options').then(function(o){ OPT = o; fillOptions(); tplBuildGrid(); $('sound').onchange = locks; onStyle(); });
  window.fillPresets = function(){ var ps = window.PRESETS || []; $('preset').innerHTML = ps.map(function(p, i){ var lbl = LANG === 'tr' ? p.name : (p.name_en || (p.name.replace(/\s*\(.*\)\s*$/, '') + (p.brief && p.brief.genre ? ' (' + p.brief.genre + ')' : ''))); return '<option value="' + i + '">' + esc(lbl) + '</option>'; }).join(''); };
  api('/api/presets').then(function(ps){ window.PRESETS = ps; fillPresets(); });
  loadPacks(true); est(); status(); setInterval(status, 6000);
  if(location.hash === '#gen'){ tab('gen'); } else if(location.hash === '#assets'){ tab('assets'); } else if(location.hash === '#ai'){ tab('ai'); } else if(location.hash === '#ana'){ tab('ana'); } else if(location.hash.indexOf('#run/') === 0){ showRun(location.hash.slice(5), true); } else { tab('runs'); }
}
function modInfo(id){ return (OPT.module || []).filter(function(m){ return m.id === id; })[0]; }
function onModule(quiet){
  var id = $('module').value, m = id && modInfo(id);
  $('mechWrap').style.display = id ? 'none' : '';
  document.querySelectorAll('#mgrid button').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-m') === id); });
  $('modem').textContent = '';
  $('modhint').innerHTML = m ? t('modhint1', esc(mlabel(m)), esc(m.mechanic)) : t('modhint0');
  locks();
}
function onStyle(){
  var id = $('vstyle').value, v = (OPT.visual_styles || []).filter(function(x){ return x.id === id; })[0];
  $('vsWrap').style.display = id ? 'none' : '';
  if(v){ var lk = v.locks || {}; ['preferred_style','preferred_scene','preferred_font','preferred_character'].forEach(function(k){ $(k).value = lk[k] || ''; }); $('vshint').innerHTML = t('vs1', esc(v.words)); } else { $('vshint').textContent = t('vs0'); }
  locks();
}
var ART_MODE = 'builtin';
function setArtMode(m){
  ART_MODE = m;
  ['builtin','pack','ai'].forEach(function(k){ var b = $('am-' + k); if(b){ b.classList.toggle('on', k === m); } });
  $('gen_ai_art').checked = (m === 'ai');
  if(m === 'builtin'){ $('asset_pack').value = ''; }
  if(m === 'pack' && !$('asset_pack').value && PACKS.length){ $('asset_pack').value = PACKS[0].id; }
  if($('packPickWrap')){ $('packPickWrap').style.display = (m === 'pack') ? '' : 'none'; }
  if(m === 'ai'){ $('asset_pack').value = ''; }
  $('aiPlan').style.display = (m === 'ai') ? '' : 'none';
  if($('aiPlanDesc')){ $('aiPlanDesc').innerHTML = t('ai_plan_body'); }
  $('go').textContent = (m === 'ai') ? t('go_ai') : t('go');
  if($('goSticky')){ $('goSticky').textContent = $('go').textContent; }
  onPack(true); est();
}
function onPack(fromMode){
  var id = $('asset_pack').value, p = PACKS.filter(function(x){ return x.id === id; })[0];
  if(!fromMode){
    if(id && ART_MODE !== 'pack'){ ART_MODE = 'pack'; $('gen_ai_art').checked = false; $('aiPlan').style.display = 'none'; ['builtin','pack','ai'].forEach(function(k){ var b = $('am-' + k); if(b){ b.classList.toggle('on', k === 'pack'); } }); $('go').textContent = t('go'); }
    else if(!id && ART_MODE === 'pack'){ ART_MODE = 'builtin'; ['builtin','pack','ai'].forEach(function(k){ var b = $('am-' + k); if(b){ b.classList.toggle('on', k === 'builtin'); } }); }
  }
  if($('packPickWrap')){ $('packPickWrap').style.display = (ART_MODE === 'pack') ? '' : 'none'; }
  $('pkhint').innerHTML = p ? '' + t('pkhint1', esc(p.name), esc(p.owner), p.images, p.audio) : t('pkhint0');
  locks(); est();
}
function setBrief(b){
  ['game_name','genre','audience','tone','cta_text'].forEach(function(k){ $(k).value = b[k] || ''; });
  $('brand_rules').value = (b.brand_rules || []).join(', '); $('max_variants').value = b.max_variants || 6; $('nv').textContent = $('max_variants').value;
  $('module').value = b.preferred_module || ''; onModule(); $('core_mechanic').value = b.preferred_module ? '' : (b.core_mechanic || '');
  $('vstyle').value = ''; onStyle(); $('visual_style').value = b.visual_style || '';
  ['preferred_style','preferred_scene','preferred_font','preferred_character'].forEach(function(k){ $(k).value = b[k] || ''; });
  $('sound').value = b.sound === false ? '0' : '1'; $('asset_pack').value = b.asset_pack || ''; $('language').value = b.language || 'en'; $('store_url').value = b.store_url || '';
  var bt = b.brand_theme; $('use_brand').checked = !!bt; if(bt){ $('bk_primary').value = bt.bg; $('bk_accent').value = bt.accent; $('bk_cta').value = bt.cta_bg; }
  onPack(); locks(); est();
}
function loadPreset(){ var p = window.PRESETS && window.PRESETS[$('preset').value]; if(p){ setBrief(p.brief); $('err').textContent = ''; } syncTry(); setTimeout(syncTry, 300); }
function syncTry(){ var b = $('tryEx'); if(b){ b.style.display = $('game_name') && !$('game_name').value.trim() ? '' : 'none'; } }
function tryExample(){ loadPreset(); var g = $('go'); if(g){ g.scrollIntoView({ block: 'center', behavior: 'smooth' }); g.focus(); } }
document.addEventListener('DOMContentLoaded', function(){ if($('game_name')){ $('game_name').addEventListener('input', syncTry); } setTimeout(syncTry, 400); });
function locks(){
  var out = [], map = { preferred_style: 'l_style', preferred_scene: 'l_scene', preferred_font: 'l_font', preferred_character: 'l_char' };
  if($('module').value){ var m = OPT && modInfo($('module').value); out.push('<span class="chip acc">' + t('l_module') + ': ' + '' + esc($('module').value) + '</span>'); }
  Object.keys(map).forEach(function(k){ if($(k) && $(k).value){ out.push('<span class="chip acc">' + t(map[k]) + ': ' + esc($(k).value) + '</span>'); } });
  if($('sound') && $('sound').value === '0'){ out.push('<span class="chip acc">' + t('l_muted') + '</span>'); }
  if($('asset_pack') && $('asset_pack').value){ out.push('<span class="chip acc">' + t('l_pack') + ': ' + esc($('asset_pack').value) + '</span>'); }
  $('lockchips').innerHTML = out.join('') || '<span class="chip">' + t('nolocks') + '</span>';
}
function est(){ var n = +$('max_variants').value, nj = $('no_judge').checked, ai = $('gen_ai_art').checked ? 3.5 : 0; var txt = t('est', Math.round((nj ? 2.5 + n * 0.12 : 2.5 + n * 0.7) + ai), Math.round((nj ? 4 + n * 0.2 : 4 + n * 0.9) + ai)); $('est').textContent = txt; if($('estSticky')){ $('estSticky').textContent = txt; } }
function briefFromForm(){
  var mid = $('module').value, m = mid && modInfo(mid), sid = $('vstyle').value, sv = (OPT.visual_styles || []).filter(function(x){ return x.id === sid; })[0];
  var b = { game_name: $('game_name').value.trim(), genre: $('genre').value.trim(), audience: $('audience').value.trim(), tone: $('tone').value.trim(),
    core_mechanic: mid ? m.mechanic : $('core_mechanic').value.trim(), cta_text: $('cta_text').value.trim(),
    brand_rules: $('brand_rules').value.split(',').map(function(x){ return x.trim(); }).filter(Boolean), visual_style: sid ? sv.words : $('visual_style').value.trim(),
    max_variants: +$('max_variants').value, language: $('language').value || 'en', store_url: $('store_url').value.trim(), sound: $('sound').value === '1', preferred_module: mid, asset_pack: $('asset_pack').value };
  ['preferred_style','preferred_scene','preferred_font','preferred_character'].forEach(function(k){ b[k] = $(k).value; });
  return b;
}
function generate(){
  $('err').textContent = ''; $('okmsg').textContent = ''; $('go').disabled = true;
  var brief = briefFromForm(), opts = { no_judge: $('no_judge').checked, model: $('model').value.trim() || null, judge_model: $('judge_model').value.trim() || null, lang: LANG, generate_assets: $('gen_ai_art').checked, asset_style: $('gen_ai_style').value };
  var kit = $('use_brand').checked ? api('/api/brandkit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ primary: $('bk_primary').value, accent: $('bk_accent').value, cta: $('bk_cta').value }) }) : Promise.resolve(null);
  kit.then(function(k){
    if(k && k.error){ throw new Error(k.error); }
    if(k){ brief.brand_theme = k.brand_theme; if(k.adjusted && k.adjusted.length){ $('okmsg').textContent = t('bk_adj', k.adjusted.join('; ')); } }
    return api('/api/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ brief: brief, options: opts }) });
  }).then(function(r){
    $('go').disabled = false;
    if(!r.ok){ $('err').textContent = (r.error || t('error')) + (r.details ? '\n- ' + r.details.join('\n- ') : ''); return; }
    startLoading(r.id, brief);
  }).catch(function(e){ $('go').disabled = false; $('err').textContent = String(e && e.message || e); });
}
/* ---------------- loading screen ---------------- */
var STAGES = [['st_module', /\[modül\]/], ['st_config', /\[config\]/], ['st_gates', /\[kapılar\]/], ['st_variants', /\[varyant\]/], ['st_warn', /inceleme hazırlığı|hook_match=/], ['st_report', /Rapor:|Report:/]];
var THEME_STAGES = [['st_theme', /\[tema\] plan/], ['st_art', /\[sanat\]/], ['st_critic', /\[eleştirmen\]/], ['st_pack', /\[paket\]/], ['st_variants', /\[varyant\]/], ['st_repair', /\[ajan\]/], ['st_report', /Rapor:|Report:/]];
function themeGo(){
  var theme = $('th_text').value.trim(); $('thErr').textContent = '';
  if(theme.length < 3){ $('thErr').textContent = t('th_short'); return; }
  $('thGo').disabled = true;
  api('/api/theme-run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ theme: theme }) }).then(function(r){
    $('thGo').disabled = false;
    if(!r.ok){ $('thErr').textContent = r.error || t('error'); return; }
    startLoading(r.id, { game_name: theme, genre: 'cannon_smash', preferred_module: 'cannon_smash' }, THEME_STAGES);
  }).catch(function(e){ $('thGo').disabled = false; $('thErr').textContent = String(e && e.message || e); });
}
/* display translation of log lines (stage detection is done with raw Turkish text, only display is translated) */
var LOGTR = [[/\[tema\] plan hazır:/g, '[theme] plan ready:'], [/\[tema\]/g, '[theme]'], [/\[sanat\]/g, '[art]'], [/\[eleştirmen\]/g, '[critic]'], [/ kabul, reddedilen:/g, ' accepted, rejected:'], [/ kabul$/gm, ' accepted'], [/ yeniden çizildi/g, ' redrawn'], [/tur (\d+): (\d+\/\d+) düzeldi/g, 'round $1: $2 fixed'], [/\[paket\]/g, '[pack]'], [/ görsel,/g, ' pictures,'], [/kalite kapısından geçmedi/g, 'failed the quality gate'], [/ deneme\)/g, ' tries)'], [/\[ajan\]/g, '[agent]'], [/ onarılıyor:/g, ' being repaired:'], [/\[modül\]/g, '[module]'], [/müşteri tercihi/g, 'your choice'], [/\[kapılar\]/g, '[gates]'], [/\[varyant\]/g, '[variant]'], [/\[hat\]/g, '[pipeline]'], [/\[revizyon /g, '[revision '], [/(\d+) istek işlendi: (\d+) yeni varyant/g, '$1 request(s) processed: $2 new variant(s)'], [/diğerleri:/g, 'others:'], [/deneme (\d+)/g, 'attempt $1'], [/: geçerli/g, ': valid'], [/reddedildi/g, 'rejected'],
  [/G1-G17 tamam/g, 'G1-G17 passed'], [/kalan:/g, 'remaining:'], [/denetlenmedi/g, 'not checked'], [/eski çıktı yedeklendi/g, 'previous output backed up'], [/inceleme hazırlığı \(yasaklı ifade \+ hakem\)/g, 'review prep (forbidden phrases + judge)'],
  [/CTA yazı\/zemin kontrastı/g, 'CTA text/background contrast'], [/CTA zemin\/sayfa kontrastı/g, 'CTA background/page contrast'], [/metin\/sayfa kontrastı/g, 'text/page contrast'], [/renk '#rrggbb' biçiminde olmalı/g, "color must be '#rrggbb'"],
  [/yasaklı ifade/g, 'forbidden phrase'], [/çizilmiş ikon setinde yok; yalnız şunlardan seç:[^\n]*/g, 'is not in the drawn icon set'], [/emoji beklenir \(harf\/rakam yok, ≤8 karakter\)/g, 'an emoji is expected (no letters/digits, max 8 chars)'],
  [/en az (\w+) \((\d+)\) kadar olmalı/g, 'must be at least $1 ($2)'], [/ortak emoji içermemeli \(ayrım belirsiz olur\)/g, 'must not share emojis'], [/tekrar içermemeli/g, 'must not repeat'], [/atlanamaz/g, 'cannot be jumped'], [/zıplama süresi/g, 'jump time'], [/engeller arası süre/g, 'time between obstacles'],
  [/JSON çözümlenemedi/g, 'could not parse JSON'], [/metni değiştir veya font olarak/g, 'change the text or choose font'], [/harflerini içermiyor/g, 'letters are missing'],
  [/Durum:/g, 'Status:'], [/modül:/g, 'module:'], [/toplam:/g, 'total:'], [/süre:/g, 'time:'], [/çıktı:/g, 'output:'], [/Rapor:/g, 'Report:'], [/ sn\b/g, ' s'], [/bitti (\d+) varyant/g, 'done, $1 variants'], [/İnsan incelemesi:/g, 'Human review:']];
function trLog(s){ if(LANG !== 'en'){ return s; } LOGTR.forEach(function(r){ s = s.replace(r[0], r[1]); }); return s; }
function stageIdx(tx, st){ var d = -1; (st || STAGES).forEach(function(s, i){ if(s[1].test(tx)){ d = i; } }); return d; }
function startLoading(id, brief, stages){
  var m = brief.preferred_module && modInfo(brief.preferred_module), em = '';
  LOAD = { id: id, offset: 0, log: '', t0: Date.now(), tip: 0, done: false, brief: brief, stages: stages || STAGES }; JOBLOG[id] = ''; OFFS[id] = 0;
  var sp = $('orbit').querySelectorAll('span'); sp[0].textContent = em; sp[1].textContent = '';
  $('lbox').className = 'lbox'; $('loading').classList.add('on'); $('ltitle').innerHTML = esc(t('ld_title')) + ' <span class="dots"><i></i><i></i><i></i></span>'; $('lsub').textContent = [brief.game_name, brief.max_variants ? brief.max_variants + ' ' + t('ld_variants') : ''].filter(Boolean).join(' · ');
  $('lbtn').innerHTML = '<button class="sec" onclick="bg()">' + t('ld_bg') + '</button><button class="sec danger" onclick="cancelLoad()">' + t('cancel') + '</button>';
  renderLoad('', 'running', 0); tipTick(); pollLoad();
}
function renderLoad(log, status, pos){
  var st = LOAD.stages, d = stageIdx(log, st), done = status === 'done';
  $('lstages').innerHTML = st.map(function(s, i){ return '<span class="lstage ' + (done || i <= d ? 'done' : (i === d + 1 && status === 'running' ? 'now' : '')) + '">' + t(s[0]) + '</span>'; }).join('');
  var pct = done ? 100 : Math.max(4, Math.round(100 * (d + 1) / st.length));
  if(!done && st === THEME_STAGES){ var art = log.match(/\[sanat\] (\d+)\/(\d+)/g); if(art && d <= 1){ var q = art[art.length - 1].match(/(\d+)\/(\d+)/); pct = 10 + Math.round(70 * q[1] / q[2]); } }
  $('lbar').style.width = pct + '%';
  var lines = log.split('\n').filter(function(x){ return st === THEME_STAGES ? x.charAt(0) === '[' : x.trim(); }), last = lines.length ? lines[lines.length - 1] : '';
  var el = Math.round((Date.now() - LOAD.t0) / 1000);
  $('llast').textContent = status === 'queued' ? t('queued', pos) : (trLog(last).slice(0, 90) + ' · ' + Math.floor(el / 60) + ':' + ('0' + el % 60).slice(-2));
}
function pollLoad(){
  if(!LOAD || LOAD.done){ return; }
  api('/api/job/' + LOAD.id + '?offset=' + LOAD.offset).then(function(r){
    if(!LOAD){ return; }
    LOAD.offset = r.offset; LOAD.log += r.log || ''; JOBLOG[LOAD.id] = LOAD.log; OFFS[LOAD.id] = r.offset;
    renderLoad(LOAD.log, r.status, r.position);
    if(r.status === 'done'){ LOAD.done = true; finishLoad(r); return; }
    if(['failed', 'cancelled', 'interrupted'].indexOf(r.status) >= 0){ LOAD.done = true; failLoad(r); return; }
    setTimeout(pollLoad, 1000);
  }).catch(function(){ setTimeout(pollLoad, 2000); });
}
function tipTick(){ if(!LOAD || LOAD.done){ return; } var T = t('tips'); $('ltip').innerHTML = '' + T[LOAD.tip % T.length]; LOAD.tip++; setTimeout(tipTick, 6500); }
function finishLoad(r){
  $('lbox').className = 'lbox done'; $('ltitle').textContent = t('ready'); $('lsub').textContent = t('built', LOAD.brief.game_name || ''); renderLoad(LOAD.log, 'done', 0); $('ltip').innerHTML = t('readytip');
  var id = r.run_id; confetti();
  $('lbtn').innerHTML = '<button class="primary" onclick="closeLoad();preview(\'' + id + '\')">' + t('preview') + '</button><a href="/review?run=' + encodeURIComponent(id) + '"><button class="sec">' + t('review') + '</button></a><button class="sec" onclick="closeLoad();report(\'' + id + '\')">' + t('report') + '</button><button class="sec" onclick="closeLoad();tab(\'gen\')">' + t('newgen') + '</button>';
}
function failLoad(r){
  $('lbox').className = 'lbox fail'; $('ltitle').textContent = r.status === 'cancelled' ? t('cancelled') : t('failed'); $('lsub').textContent = r.error || '';
  $('llast').textContent = ''; $('ltip').innerHTML = t('failtip');
  $('lbtn').innerHTML = '<button class="primary" onclick="closeLoad();tab(\'gen\')">' + t('back') + '</button><button class="sec" onclick="closeLoad();tab(\'runs\')">' + t('seelog') + '</button>';
}
function closeLoad(){ $('loading').classList.remove('on'); LOAD = null; }
function bg(){ $('loading').classList.remove('on'); if(LOAD){ LOAD.done = true; } LOAD = null; tab('runs'); }
function cancelLoad(){ if(LOAD && confirm(t('confirm_cancel'))){ api('/api/job/' + LOAD.id + '/cancel', { method: 'POST' }); } }
function confetti(){ var cols = ['#6aa9ff', '#b48cff', '#ffd23f', '#ff6bcb', '#4cc38a']; for(var i = 0; i < 60; i++){ var c = document.createElement('div'); c.className = 'conf'; c.style.left = Math.random() * 100 + 'vw'; c.style.background = cols[i % 5]; c.style.animationDuration = (1.6 + Math.random() * 1.6) + 's'; c.style.animationDelay = Math.random() * .5 + 's'; document.body.appendChild(c); setTimeout(function(x){ x.remove(); }, 4200, c); } }
/* ---------------- state, jobs, productions ---------------- */
function status(){
  api('/api/status').then(function(s){
    var allOk = s.ollama && Object.keys(s.need).every(function(m){ return s.need[m].ok; });
    var cls = !s.ollama ? 'bad' : (s.running ? 'warn' : (allOk ? '' : 'warn'));
    var lbl = !s.ollama ? t('ollama_off') : (s.running ? t('running') : 'Local AI Ready');
    if(s.queued){ lbl += ' · ' + s.queued; }
    var miss = Object.keys(s.need || {}).filter(function(m){ return !s.need[m].ok; });
    var aw = $('aiWarn');
    if(aw){ aw.style.display = (!s.ollama || miss.length) ? '' : 'none'; aw.textContent = !s.ollama ? t('aiwarn_off') : (miss.length ? t('aiwarn_miss', miss.join(', ')) : ''); }
    var rows = '<div class="sr"><span>Ollama</span><span class="chip ' + (s.ollama ? 'ok' : 'bad') + '">' + t(s.ollama ? 'ollama_ok' : 'ollama_off') + '</span></div>';
    Object.keys(s.need).forEach(function(m){ rows += '<div class="sr"><span>' + esc(m) + '</span><span class="chip ' + (s.need[m].ok ? 'ok' : 'bad') + '">' + (s.need[m].ok ? 'ready' : t('missing')) + '</span></div>'; });
    rows += '<div class="sr"><span>Queue</span><span class="chip ' + (s.running ? 'warn' : '') + '">' + t(s.running ? 'running' : 'idle') + (s.queued ? ' · ' + t('queuedn', s.queued) : '') + '</span></div>';
    var wasOpen = $('chips').querySelector('.st-wrap.open') ? ' open' : '';
    $('chips').innerHTML = '<div class="st-wrap' + wasOpen + '"><button type="button" class="st-pill ' + cls + '" onclick="event.stopPropagation();this.parentNode.classList.toggle(\'open\')"><i class="dot"></i>' + esc(lbl) + ' ▾</button><div class="st-pop">' + rows + '</div></div>';
  }).catch(function(){ $('chips').innerHTML = '<span class="chip bad">' + t('noserver') + '</span>'; });
}
document.addEventListener('click', function(e){
  var w = $('chips') && $('chips').querySelector('.st-wrap.open');
  if(w && !w.contains(e.target)){ w.classList.remove('open'); }
  var sp = $('twSavePop');
  if(sp && sp.style.display === 'flex' && !sp.contains(e.target)){ sp.style.display = 'none'; }
});
function jobHtml(j){
  var st = t('s_' + j.status), cls = { done: 'ok', failed: 'bad', running: 'warn', queued: '', cancelled: 'bad', interrupted: 'bad' }[j.status] || '';
  var b = j.brief || {}, log = JOBLOG[j.id] || '', d = stageIdx(log), pct = j.status === 'done' ? 100 : Math.round(100 * (d + 1) / STAGES.length);
  var stages = STAGES.map(function(s, i){ return '<span class="stage ' + (i <= d || j.status === 'done' ? 'done' : (j.status === 'running' && i === d + 1 ? 'now' : '')) + '">' + t(s[0]) + '</span>'; }).join('');
  var dur = j.finished && j.started ? Math.round(j.finished - j.started) + ' ' + t('sec') : (j.started ? Math.round(Date.now() / 1000 - j.started) + ' ' + t('sec') : '');
  var btns = '';
  if(j.status === 'running' || j.status === 'queued'){ btns += '<button class="sec danger" onclick="cancelJob(\'' + j.id + '\')">' + t('cancel') + '</button>'; }
  if(j.status === 'done' && j.run_id && j.kind !== 'artgen'){ btns += '<button class="sec" onclick="preview(\'' + j.run_id + '\')">' + t('preview') + '</button> <button class="sec" onclick="openTweaker(\'' + j.run_id + '\')">Tweaker</button> <button class="sec" onclick="openExport(\'' + j.run_id + '\')">Ad Export</button> <button class="sec" onclick="openVideo(\'' + j.run_id + '\')">Video Ad</button> <a href="/review?run=' + esc(j.run_id) + '"><button class="sec">' + t('review') + '</button></a> <button class="sec" onclick="report(\'' + j.run_id + '\')">' + t('report') + '</button>'; }
  var isOpen = ($('jlog-' + j.id) && $('jlog-' + j.id).open) ? ' open' : '';
  return '<div class="job" id="job-' + j.id + '"><div class="top"><b>' + esc(b.game_name) + '</b><span class="chip ' + cls + '">' + st + (j.position ? ' (#' + j.position + ')' : '') + '</span><span class="chip">' + esc(b.genre) + '</span><span class="chip">' + (b.max_variants || '') + ' ' + t('ld_variants') + '</span><span class="chip">' + dur + '</span><span style="margin-left:auto;display:flex;gap:8px">' + btns + '</span></div>' +
    (j.status !== 'queued' ? '<div class="stages">' + stages + '</div><div class="bar"><i style="width:' + pct + '%"></i></div><details id="jlog-' + j.id + '"' + isOpen + ' style="margin-top:6px"><summary style="cursor:pointer;font-size:11px;color:var(--mut);font-weight:600">Technical log</summary><pre class="log" id="log-' + j.id + '">' + esc(trLog(log)) + '</pre></details>' : '') +
    (j.error && j.status !== 'done' ? '<div class="err">' + esc(j.error) + '</div>' : '') + '</div>';
}
var ALL_RUNS = [];
var GATE_EN = {G1_boyut:'file size',G2d_harici_istek_yok:'no external requests',G2s_harici_kaynak_yok:'no external resources',G3d_cta_open:'CTA opens store',G3d_tek_cagri:'single store call',G3s_mraid_open:'MRAID open',G3s_ready_bekliyor:'waits for MRAID ready',G4_yukleniyor_hatasiz:'loads without errors',G5_cta_cerceve_icinde:'CTA inside frame',G6_kontrast:'contrast',G6_siki:'tight layout',G7_boyut:'tap-target size',G8_ortulu_degil:'CTA not covered',G10_ilk_dokunus:'first touch',G12_ses_ilk_etkilesimde_sessiz:'silent until first touch',G13_webgl_yedek:'WebGL fallback',G14_yuklenme_suresi:'load time',G15_touch_drag:'touch drag',G16_tek_cagri:'single call',G17_config:'config',G18_metin_tasmiyor:'text fits',G19_viewports:'viewports',G20_renk_koru:'colours kept',Gp_oynanabilir:'playable'};
function gateLabel(k){ var m = /^([^\[]+)(\[.\])?$/.exec(k || ''); var b = m ? m[1] : k; var o = m && m[2] ? m[2] : ''; return GATE_EN[b] ? (b.split('_')[0] + ' ' + GATE_EN[b] + o) : k; }
document.addEventListener('DOMContentLoaded', function(){ ['game_name','cta_text','genre','audience','tone'].forEach(function(id){ var l = $(id) && $(id).parentNode.querySelector('label'); if(l){ l.classList.add('req'); } }); });
function a11yLabels(){ document.querySelectorAll('select,input:not([type=hidden]),textarea').forEach(function(e){
  if(e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || (e.id && document.querySelector('label[for="' + e.id + '"]')) || e.closest('label') || (e.parentElement && e.parentElement.querySelector('label'))){ return; }
  var p = e.previousElementSibling, txt = e.getAttribute('placeholder') || e.getAttribute('title') || (p && p.innerText) || (e.parentElement && e.parentElement.previousElementSibling && e.parentElement.previousElementSibling.innerText) || '';
  txt = txt.replace(/\s+/g, ' ').trim().slice(0, 80); if(txt){ e.setAttribute('aria-label', txt); } }); }
document.addEventListener('DOMContentLoaded', function(){ setTimeout(a11yLabels, 600); });
function kbClick(e){ if((e.key === 'Enter' || e.key === ' ') && e.target === e.currentTarget){ e.preventDefault(); e.currentTarget.click(); } }
/* ---------------- template mode (studio/templaterun.py) ---------------- */
var TPL = { theme: null, module: '', pools: null, palettes: [], example: {}, max: 30, timer: null, seq: 0 };
var TPL_AXES = ['hook', 'cta', 'palette', 'style', 'scene', 'character', 'difficulty'];
function setMode(m){
  m = m === 'brief' ? 'brief' : 'tpl'; try { localStorage.setItem('pas_mode', m); } catch(e){}
  $('p-gen').classList.toggle('tpl', m === 'tpl'); $('tplMode').style.display = m === 'tpl' ? '' : 'none'; $('briefMode').style.display = m === 'tpl' ? 'none' : '';
  $('m-tpl').classList.toggle('on', m === 'tpl'); $('m-brief').classList.toggle('on', m === 'brief'); $('m-tpl').setAttribute('aria-pressed', m === 'tpl'); $('m-brief').setAttribute('aria-pressed', m === 'brief');
  if(m === 'tpl'){ tplBuildGrid(); }
}
function tplThumbs(){
  if(TPL.thumbTimer){ clearInterval(TPL.thumbTimer); }
  api('/api/template-thumbs', { method: 'POST' }).then(function(r){
    if(!r.missing){ return; } var tries = 0;
    TPL.thumbTimer = setInterval(function(){
      var miss = document.querySelectorAll('#tplGrid .tph.miss');
      if(!miss.length || ++tries > 60){ clearInterval(TPL.thumbTimer); return; }
      miss.forEach(function(el){ var im = new Image(), img = el.querySelector('img'); im.onload = function(){ img.src = im.src; el.classList.remove('miss'); }; im.src = img.getAttribute('src').split('?')[0] + '?t=' + Date.now(); });
    }, 3000);
  }).catch(function(){});
}
function tplBuildGrid(){
  if(!OPT || !$('tplGrid')){ return; }
  $('tplGrid').innerHTML = OPT.module.map(function(m){ return '<button type="button" data-tm="' + esc(m.id) + '" onclick="tplPick(\'' + esc(m.id) + '\')"><div class="tph"><img alt="" loading="lazy" src="/api/template-thumb/' + encodeURIComponent(m.id) + '.jpg" onerror="this.parentNode.classList.add(\'miss\')"></div><div class="tpn">' + esc(mlabel(m)) + '</div></button>'; }).join('');
  tplThumbs();
  if(!TPL.module || !OPT.module.some(function(m){ return m.id === TPL.module; })){ TPL.module = ''; if(OPT.module[0]){ tplPick(OPT.module[0].id); } }
  else { tplMarkGrid(); }
}
function tplMarkGrid(){ document.querySelectorAll('#tplGrid button').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-tm') === TPL.module); }); }
function tplPick(id){ TPL.module = id; tplMarkGrid(); tplLoadPools(); }
function tplLangChanged(){ tplLoadPools(); }
function tplLoadPools(){
  var lang = $('tpl_lang').value || 'en', mod = TPL.module; if(!mod){ return; }
  api('/api/template-pools?module=' + encodeURIComponent(mod) + '&language=' + encodeURIComponent(lang)).then(function(r){
    if(r.error || r.module !== TPL.module){ return; }
    TPL.pools = r.pools; TPL.palettes = r.palettes; TPL.max = r.max; TPL.example = r.example || {};
    $('tpl_title').placeholder = TPL.example.title || ''; $('tpl_cta').placeholder = TPL.example.cta || 'PLAY FREE'; $('tpl_hook').placeholder = TPL.example.hook || ''; $('tpl_win').placeholder = TPL.example.win || '';
    tplBuildAxes(); tplChanged();
  });
}
function tplRelabel(){
  if(!$('tplAxes') || !$('ax_hook')){ return; }
  TPL_AXES.forEach(function(ax){
    var lab = $('ax_on_' + ax) && $('ax_on_' + ax).parentNode; if(lab){ lab.lastChild.textContent = ' ' + t('tpl_vary') + ': ' + t('ax_' + ax); }
    var bt = $('ax_' + ax).querySelector('.tpl-axis-h button'); if(bt){ bt.textContent = t('tpl_builtin'); }
    var ta = $('ax_v_' + ax); if(ta && ta.tagName === 'TEXTAREA'){ ta.placeholder = t('tpl_lines'); ta.setAttribute('aria-label', t('ax_' + ax)); }
  });
  tplPlan();
}
function tplBuildAxes(){
  var P = TPL.pools || {};
  $('tplAxes').innerHTML = TPL_AXES.map(function(ax){
    var body = '';
    if(ax === 'hook' || ax === 'cta'){
      body = '<textarea id="ax_v_' + ax + '" oninput="tplChanged()" aria-label="' + esc(t('ax_' + ax)) + '" placeholder="' + esc(t('tpl_lines')) + '"></textarea>';
    } else {
      var vals = P[ax] || [];
      body = '<div class="tpl-chips" id="ax_v_' + ax + '">' + vals.map(function(v){
        if(ax === 'palette'){ var th = TPL.palettes[v] || {}; return '<button type="button" class="sw" data-v="' + v + '" aria-label="' + esc(t('ax_palette')) + ' ' + (v + 1) + '" onclick="tplToggle(this)"><i style="background:' + esc(th.bg) + '"></i><i style="background:' + esc(th.accent) + '"></i><i style="background:' + esc(th.cta_bg) + '"></i></button>'; }
        return '<button type="button" data-v="' + esc(v) + '" onclick="tplToggle(this)">' + esc(v) + '</button>';
      }).join('') + '</div>';
    }
    return '<div class="tpl-axis off" id="ax_' + ax + '"><div class="tpl-axis-h"><label><input type="checkbox" id="ax_on_' + ax + '" onchange="tplAxisOn(\'' + ax + '\')"> ' + esc(t('tpl_vary')) + ': ' + esc(t('ax_' + ax)) + '</label><button type="button" class="sec sm" onclick="tplBuiltin(\'' + ax + '\')">' + esc(t('tpl_builtin')) + '</button></div><div class="tpl-body">' + body + '</div></div>';
  }).join('');
  if($('tpl_brand') && $('tpl_brand').checked){ var pal = $('ax_on_palette'); if(pal){ pal.disabled = true; } }
}
function tplAxisOn(ax){ $('ax_' + ax).classList.toggle('off', !$('ax_on_' + ax).checked); tplChanged(); }
function tplToggle(b){ b.classList.toggle('on'); tplChanged(); }
function tplBuiltin(ax){
  $('ax_on_' + ax).checked = true; $('ax_' + ax).classList.remove('off');
  if(ax === 'hook' || ax === 'cta'){ $('ax_v_' + ax).value = (TPL.pools[ax] || []).join('\n'); }
  else { document.querySelectorAll('#ax_v_' + ax + ' button').forEach(function(b){ b.classList.add('on'); }); }
  tplChanged();
}
function tplSpec(){
  var base = {}, lang = $('tpl_lang').value || 'en';
  [['tpl_title', 'title'], ['tpl_cta', 'cta'], ['tpl_hook', 'hook'], ['tpl_win', 'win'], ['tpl_store', 'store_url']].forEach(function(p){ var v = $(p[0]).value.trim(); if(v){ base[p[1]] = v; } });
  base.language = lang;
  if(TPL.theme && $('tpl_brand').checked){ base.theme = TPL.theme; }
  var matrix = {};
  TPL_AXES.forEach(function(ax){
    if(!$('ax_on_' + ax) || !$('ax_on_' + ax).checked){ return; }
    if(ax === 'palette' && $('tpl_brand').checked){ return; }
    if(ax === 'hook' || ax === 'cta'){ var seen = {}, vals = []; $('ax_v_' + ax).value.split('\n').forEach(function(x){ x = x.trim(); if(x && !seen[x]){ seen[x] = 1; vals.push(x); } }); if(vals.length){ matrix[ax] = vals; } }
    else { var sel = []; document.querySelectorAll('#ax_v_' + ax + ' button.on').forEach(function(b){ var v = b.getAttribute('data-v'); sel.push(ax === 'palette' || ax === 'difficulty' ? +v : v); }); if(sel.length){ matrix[ax] = sel; } }
  });
  return { module: TPL.module, base: base, matrix: matrix, limit: TPL.max };
}
function tplBrand(){
  var on = $('tpl_brand').checked;
  $('tplBrandPick').style.display = on ? '' : 'none';
  var pal = $('ax_on_palette'); if(pal){ pal.disabled = on; if(on){ pal.checked = false; $('ax_palette').classList.add('off'); } }
  if(!on){ TPL.theme = null; $('tplBrandNote').textContent = ''; tplChanged(); return; }
  api('/api/brandkit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ primary: $('tpl_bk_pri').value, accent: $('tpl_bk_acc').value, cta: $('tpl_bk_cta').value }) }).then(function(r){
    if(r.error){ TPL.theme = null; $('tplBrandNote').textContent = r.error; return; }
    TPL.theme = r.brand_theme;
    $('tplBrandNote').textContent = (r.adjusted && r.adjusted.length) ? t('tplbk_adj', r.adjusted.join('; ')) : t('tplbk_ok');
    tplChanged();
  });
}
function tplChanged(){ clearTimeout(TPL.timer); TPL.timer = setTimeout(tplPlan, 400); }
function tplPlan(){
  var box = $('tplPlan'); if(!box || !TPL.module){ return; }
  var seq = ++TPL.seq, ng = $('tpl_nogates').checked;
  api('/api/template-plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ spec: tplSpec() }) }).then(function(r){
    if(seq !== TPL.seq){ return; }
    if(r.error){ box.className = 'tpl-plan bad'; box.textContent = r.error; $('tplGo').disabled = true; return; }
    box.className = 'tpl-plan'; $('tplGo').disabled = false;
    box.textContent = (ng ? t('tpl_plan_ng', r.count) : t('tpl_plan', r.count, Math.max(1, Math.ceil(r.est_seconds / 60)))) + (r.skipped ? t('tpl_plan_skip', r.skipped) : '');
  });
}
function loadSample(){
  var spec = { module: 'tap_score', base: { title: 'Sample · Pop Party', language: LANG === 'tr' ? 'tr' : 'en' }, matrix: { palette: [0, 1, 2], style: ['polished', 'jelly'] }, limit: 6 };
  api('/api/template-run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ spec: spec, options: { gates: true } }) }).then(function(r){
    if(!r.ok){ alert(r.error || t('es_sample_err')); return; }
    startLoading(r.id, { game_name: spec.base.title, genre: 'tap_score', preferred_module: 'tap_score' });
  }).catch(function(){ alert(t('es_sample_err')); });
}
function tplGenerate(){
  $('tplErr').textContent = ''; if(!TPL.module){ $('tplErr').textContent = t('tpl_none'); return; }
  $('tplGo').disabled = true;
  var spec = tplSpec(), m = modInfo(TPL.module);
  api('/api/template-run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ spec: spec, options: { gates: !$('tpl_nogates').checked } }) }).then(function(r){
    $('tplGo').disabled = false;
    if(!r.ok){ $('tplErr').textContent = r.error || t('error'); return; }
    startLoading(r.id, { game_name: spec.base.title || TPL.example.title || TPL.module, genre: m ? mlabel(m) : TPL.module, preferred_module: TPL.module });
  }).catch(function(e){ $('tplGo').disabled = false; $('tplErr').textContent = String(e && e.message || e); });
}
document.addEventListener('DOMContentLoaded', function(){ var m = 'tpl'; try { m = localStorage.getItem('pas_mode') || 'tpl'; } catch(e){} setMode(m); });
function isDemoRun(r){ return /demo|test|\.old-/i.test(r.id + ' ' + (r.game || '')); }
function runDate(r){ return r.mtime ? new Date(r.mtime * 1000).toISOString().slice(0, 10) : ''; }
function renderRuns(){
  if($('runs') && $('runs').querySelector('.rmore[open]')){ return; }
  var q = ($('runSearch') ? $('runSearch').value : '').trim().toLowerCase();
  var mf = $('runModFilter') ? $('runModFilter').value : '';
  var hf = $('runHideFail') ? $('runHideFail').checked : false;
  var hd = $('runHideDemo') ? $('runHideDemo').checked : false;
  var rs = ALL_RUNS.filter(function(r){
    if(hf && !r.passed){ return false; }
    if(hd && isDemoRun(r)){ return false; }
    if(mf && r.module !== mf){ return false; }
    if(q && ((r.game || '') + ' ' + r.id + ' ' + (r.module || '')).toLowerCase().indexOf(q) < 0){ return false; }
    return true;
  });
  $('runs').innerHTML = rs.length ? rs.map(function(r){
    var m = OPT && modInfo(r.module);
    var passCls = r.passed > 0 ? 'ok' : 'bad';
    var passTxt = r.passed > 0 ? (r.passed + '/' + r.variants + ' ' + t('gatesok')) : t('gatesfail');
    var metaChips = [r.style, r.scene, r.character].filter(function(x){ return x && x !== 'none'; }).map(function(x){ return '<span class="chip">' + esc(x) + '</span>'; }).join('');
    return '<div class="run" style="cursor:pointer" tabindex="0" role="button" onkeydown="kbClick(event)" onclick="showRun(\'' + r.id + '\')"><div class="rth-w"><div class="rth"><img alt="" loading="lazy" src="/api/run/' + encodeURIComponent(r.id) + '/thumb/v00.jpg" data-run="' + esc(r.id) + '" onerror="rthMiss(this)"></div><div class="rth-b"><div class="run-top"><div><h4 style="margin:0">' + '' + esc(r.game || r.id) + '</h4><div style="color:var(--mut);font-size:11px;margin-top:2px">' + esc(runDate(r)) + ' · ' + esc(r.id) + '</div></div><div style="display:flex;align-items:center;gap:6px" onclick="event.stopPropagation()"><span class="chip ' + passCls + '">' + passTxt + '</span>' +
      '<details class="rmore"><summary title="More actions" aria-label="More actions"><svg class="ic"><use href="#i-more"/></svg></summary><div class="rmenu" style="left:auto;right:0">' +
      '<button class="sec" onclick="report(\'' + r.id + '\')">' + t('report') + '</button>' +
      '<a href="/api/run/' + encodeURIComponent(r.id) + '/ab.zip" download><button class="sec">' + t('ab_btn') + '</button></a>' +
      '<button class="sec danger" onclick="delRun(\'' + r.id + '\')">' + t('delrun') + '</button>' +
      '</div></details></div></div>' +
      '<div class="chips2"><span class="chip">' + esc(r.module || '?') + '</span>' + metaChips + '</div>' +
      '<div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--mut);margin-top:6px"><span>' + (r.decided ? t('passed', r.passed, r.variants, r.decided) : t('nodec', r.passed, r.variants)) + (r.pending ? t('pendrev', r.pending) : '') + '</span><span style="color:var(--acc2);font-weight:700;white-space:nowrap;flex-shrink:0;margin-left:12px">' + t('rw_openrun') + '</span></div></div></div></div>';
  }).join('') : emptyState('play', t('es_runs_t'), t('es_runs_h'), t('es_runs_a'), "tab('gen')", t('es_runs_s'), "loadSample()");
}
function refresh(){
  api('/api/jobs').then(function(js){
    var show = js.filter(function(j){ return ['running','queued'].indexOf(j.status) >= 0 || (Date.now() / 1000 - (j.finished || j.created)) < 3600; }).slice(0, 8);
    var need = show.filter(function(j){ return j.status === 'running' || j.status === 'queued' || !FINAL[j.id]; });
    Promise.all(need.map(function(j){ return api('/api/job/' + j.id + '?offset=' + (OFFS[j.id] || 0)).then(function(r){ OFFS[j.id] = r.offset; JOBLOG[j.id] = (JOBLOG[j.id] || '') + (r.log || ''); j.position = r.position; if(['running','queued'].indexOf(r.status) < 0){ FINAL[j.id] = true; } }); })).then(function(){
      var logs = {}; show.forEach(function(j){ var el = $('log-' + j.id); logs[j.id] = el ? el.scrollHeight - el.scrollTop - el.clientHeight < 40 : true; });
      $('jobs').innerHTML = show.length ? show.map(jobHtml).join('') : '<div class="empty">' + t('nojobs') + '</div>';
      show.forEach(function(j){ var el = $('log-' + j.id); if(el && logs[j.id]){ el.scrollTop = el.scrollHeight; } });
      var active = js.some(function(j){ return j.status === 'running' || j.status === 'queued'; });
      clearTimeout(TIMER); TIMER = setTimeout(function(){ if($('p-runs').style.display !== 'none'){ refresh(); } }, active ? 1500 : 6000);
    });
  });
  api('/api/runs').then(function(rs){
    ALL_RUNS = rs || [];
    if($('runModFilter')){
      var cur = $('runModFilter').value, mods = [];
      ALL_RUNS.forEach(function(r){ if(r.module && mods.indexOf(r.module) < 0){ mods.push(r.module); } });
      $('runModFilter').innerHTML = '<option value="">' + L('All modules', 'Tüm modüller') + ' (' + ALL_RUNS.length + ')</option>' + mods.sort().map(function(m){ return '<option value="' + esc(m) + '">' + esc(m) + '</option>'; }).join('');
      $('runModFilter').value = cur;
    }
    renderRuns();
  }).catch(function(){ $('runs').innerHTML = errorState('refresh()'); });
}
function delRun(id){
  if(!confirm(t('confirm_run'))){ return; }
  document.querySelectorAll('.rmore[open]').forEach(function(el){ el.removeAttribute('open'); });
  api('/api/run/' + encodeURIComponent(id) + '/delete', { method: 'POST' }).then(function(r){
    if(r.error){ alert(r.error); return; }
    ALL_RUNS = ALL_RUNS.filter(function(x){ return x.id !== id; });
    renderRuns();
    refresh();
  }).catch(function(e){ alert('Delete failed: ' + e); });
}
/* ---- Ad Network Export Packager ---- */
function openExport(runId){
  api('/api/run/' + runId).then(function(r){
    var vs = r.variants || [];
    if(!vs.length){ modal('<h2>Ad Network Export</h2><p class="s">No variants found in this run.</p>'); return; }
    var opts = vs.map(function(v){ return '<option value="' + esc(v.id) + '">' + esc(v.id) + (v.ok ? ' ✓' : (v.ok === null ? ' ?' : ' ✗')) + '</option>'; }).join('');
    modal('<div style="width:min(820px,90vw)"><h2>Ad Network Export — ' + esc((r.brief || {}).game_name || runId) + '</h2>' +
      '<p class="s">Package this playable with network SDK adapters and static compliance checks.</p>' +
      '<div class="row2"><div><label>Variant</label><select id="expVar" onchange="loadCompliance(\'' + runId + '\')">' + opts + '</select></div>' +
      '<div><label>Store URL override (optional)</label><input id="expUrl" placeholder="https://apps.apple.com/app/id..." onchange="loadCompliance(\'' + runId + '\')"></div></div>' +
      '<div id="expGrid" class="exp-grid"></div>' +
      '<div style="margin-top:16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">' +
      '<small style="color:var(--mut)">Includes MRAID 2.0, dapi.js, FbPlayableAd, ExitApi & Mintegral adapters + COMPLIANCE_REPORT.md</small>' +
      '<button class="primary" onclick="dlExport(\'' + runId + '\',\'all\')">Download All 6 Networks (.zip)</button></div></div>');
    loadCompliance(runId);
  });
}
function loadCompliance(runId){
  var vid = $('expVar').value, url = ($('expUrl').value || '').trim();
  var qs = url ? ('?store_url=' + encodeURIComponent(url)) : '';
  $('expGrid').innerHTML = '<div class="empty" style="grid-column:1/-1">Checking compliance…</div>';
  api('/api/run/' + runId + '/compliance/' + encodeURIComponent(vid) + qs).then(function(res){
    var list = res.networks || [];
    $('expGrid').innerHTML = list.map(function(n){
      var cls = n.status === 'pass' ? 'ok' : (n.status === 'warn' ? 'warn' : 'bad');
      var notes = (n.checks || []).map(function(c){ return (c.ok ? '✓ ' : (c.warn_only ? '! ' : '✗ ')) + c.name + (c.detail ? ' (' + c.detail + ')' : ''); }).join('<br>');
      return '<div class="exp-card"><div class="top"><b>' + esc(n.name) + '</b><span class="chip ' + cls + '">' + n.status.toUpperCase() + ' · ' + n.size_kb + ' KB</span></div>' +
        '<small>' + esc(n.sdk) + ' · .' + esc(n.format) + '</small><small>' + notes + '</small>' +
        '<button class="sec sm" style="margin-top:auto" onclick="dlExport(\'' + runId + '\',\'' + n.network + '\')">Download .' + esc(n.format) + '</button></div>';
    }).join('');
  });
}
function dlExport(runId, net){
  var vid = $('expVar').value, url = ($('expUrl').value || '').trim();
  var qs = url ? ('?store_url=' + encodeURIComponent(url)) : '';
  location.href = '/api/run/' + encodeURIComponent(runId) + '/export/' + encodeURIComponent(vid) + '/' + encodeURIComponent(net) + qs;
}
/* ---- Playable-to-Video Ad Generator (MP4) ---- */
function openVideo(runId){
  api('/api/run/' + runId).then(function(r){
    var vs = r.variants || [];
    if(!vs.length){ modal('<h2>Video Ad Generator</h2><p class="s">No variants found in this run.</p>'); return; }
    var opts = vs.map(function(v){ return '<option value="' + esc(v.id) + '">' + esc(v.id) + (v.ok ? ' ✓' : (v.ok === null ? ' ?' : ' ✗')) + '</option>'; }).join('');
    modal('<div style="width:min(760px,92vw)"><div style="display:flex;justify-content:space-between;align-items:center;gap:10px;padding-right:28px;margin-bottom:4px"><h2 style="margin:0">Video Ad Generator (MP4) — ' + esc((r.brief || {}).game_name || runId) + '</h2><button class="sec sm" onclick="closeModal();showRun(\'' + esc(runId) + '\')">← Back to Studio</button></div>' +
      '<p class="s">Record live automated gameplay of any variant directly into a social-ready H.264 MP4 (TikTok, Reels, Shorts, Meta, YouTube).</p>' +
      '<div class="row3"><div><label>Variant</label><select id="vidVar">' + opts + '</select></div>' +
      '<div><label>Aspect Ratio</label><select id="vidAsp"><option value="9:16">9:16 Portrait (TikTok / Reels)</option><option value="1:1">1:1 Square (Meta Feed)</option><option value="16:9">16:9 Landscape (YouTube)</option></select></div>' +
      '<div><label>Duration</label><select id="vidDur"><option value="8">8 seconds</option><option value="10" selected>10 seconds</option><option value="15">15 seconds</option></select></div></div>' +
      '<div class="row2" style="margin-top:8px"><div><label>Soundtrack (AAC Audio)</label><select id="vidMus"><option value="royal_harp">Royal Harp</option><option value="arcade_rush">Arcade Rush</option><option value="cozy_ukulele">Cozy Ukulele</option><option value="dungeon_tension">Dungeon Tension</option><option value="none">Silent (No Audio)</option></select></div>' +
      '<div><label>Social Hook Banner (optional)</label><input id="vidHook" placeholder="e.g. Only 3% can beat this!" maxlength="80"></div></div>' +
      '<label style="display:flex;align-items:center;gap:8px;margin-top:10px;font-weight:500"><input type="checkbox" id="vidAuto" checked style="width:auto"> Auto-play smart game moves &amp; capture End-Card CTA</label>' +
      '<div style="margin-top:14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap">' +
      '<button class="primary" id="vidGo" onclick="genVideo(\'' + runId + '\')">Render MP4 Video Ad</button>' +
      '<span id="vidSt" class="hint" style="margin:0"></span></div>' +
      '<div id="vidOut" style="margin-top:14px"></div></div>');
  });
}
function genVideo(runId){
  var b = $('vidGo'), st = $('vidSt'), out = $('vidOut');
  b.disabled = true; st.textContent = 'Recording smart gameplay + synthesizing soundtrack + encoding H.264 MP4…'; out.innerHTML = '';
  api('/api/run/' + encodeURIComponent(runId) + '/video', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ variant: $('vidVar').value, aspect: $('vidAsp').value, duration: +$('vidDur').value, autoplay: $('vidAuto').checked, music: $('vidMus').value, hook_banner: ($('vidHook').value || '').trim() })
  }).then(function(res){
    b.disabled = false;
    if(res.error){ st.textContent = 'Error: ' + res.error; return; }
    st.textContent = '✓ Ready · ' + res.width + '×' + res.height + ' · ' + res.size_kb + ' KB · audio: ' + (res.audio || 'none') + ' (' + res.elapsed_sec + 's)';
    out.innerHTML = '<div style="display:flex;flex-direction:column;align-items:center;gap:12px;padding:12px;border:1px solid var(--line);border-radius:14px;background:var(--bg2)">' +
      '<video src="' + esc(res.url) + '?t=' + Date.now() + '" controls autoplay loop playsinline style="max-height:420px;max-width:100%;border-radius:10px;box-shadow:0 8px 24px rgba(0,0,0,.35)"></video>' +
      '<a href="' + esc(res.url) + '?dl=1" download="' + esc(res.filename) + '"><button class="primary">Download ' + esc(res.filename) + ' (' + res.size_kb + ' KB)</button></a></div>';
  }).catch(function(e){ b.disabled = false; st.textContent = 'Error: ' + e; });
}


/* ---- Studio list thumbnails: made one run at a time, only for runs that have none yet ---- */
var RTH = { queue: [], busy: false, seen: {} };
function rthMiss(img){
  img.parentNode.classList.add('miss'); var id = img.getAttribute('data-run');
  if(RTH.seen[id] || RTH.queue.length >= 12){ return; } RTH.seen[id] = 1; RTH.queue.push(id); rthNext();
}
function rthNext(){
  if(RTH.busy || !RTH.queue.length){ return; } RTH.busy = true; var id = RTH.queue.shift();
  api('/api/run/' + encodeURIComponent(id) + '/thumbs', { method: 'POST' }).then(function(r){
    var tries = 0, w = setInterval(function(){
      var im = new Image(); im.onload = function(){ clearInterval(w); document.querySelectorAll('.rth img[data-run="' + id + '"]').forEach(function(e){ e.src = im.src; e.parentNode.classList.remove('miss'); }); RTH.busy = false; rthNext(); };
      im.src = '/api/run/' + encodeURIComponent(id) + '/thumb/v00.jpg?t=' + Date.now();
      if(++tries > 40){ clearInterval(w); RTH.busy = false; rthNext(); }
    }, 2000);
  }).catch(function(){ RTH.busy = false; });
}
/* ---- Run page ---- */
var RW = { id: '', data: null, filter: 'all', sel: '', thumbTimer: null, thumbTries: 0 };
var RW_PAGES = ['gen', 'runs', 'assets', 'ai', 'ana'];
var TW_BASE = '';
function twSnap(){ try { return JSON.stringify(twCollectConfig()); } catch(e){ return ''; } }
function rwDirty(){ return !!($('twVar') && TW_CFG && TW_BASE && twSnap() !== TW_BASE); }
function rwGuard(){ return !rwDirty() || confirm(t('rw_unsaved')); }
function twSwitch(v){ if(!rwGuard()){ $('twVar').value = TW_VID; return; } twLoad(v); }
window.addEventListener('beforeunload', function(e){ if(rwDirty()){ e.preventDefault(); e.returnValue = ''; } });
function rwStop(){ var f = $('rwFrame'); if(f){ f.src = 'about:blank'; f.remove(); } var e = $('twFrame'); if(e){ e.removeAttribute('srcdoc'); e.src = 'about:blank'; } }
function rwLeave(){ rwStop(); clearTimeout(TW_T); clearTimeout(TW_RL_T); TW_CFG = null; var h = $('rwEdit'); if(h){ h.innerHTML = ''; h.style.display = 'none'; } if($('rwBar')){ $('rwBar').style.display = ''; $('p-run').classList.remove('editing'); var b = document.querySelector('#p-run .rw-body'); if(b){ b.style.display = ''; } } }
function rwEditClose(){
  if(!rwGuard()){ return; }
  var id = RW.id; rwLeave();
  api('/api/run/' + encodeURIComponent(id)).then(function(r){ if(r.variants){ RW.data = r; if(!r.variants.some(function(v){ return v.id === RW.sel; })){ RW.sel = r.variants[0].id; } rwDraw(); } }).catch(function(){});
}
function rwApproved(v){ var d = v.decision && v.decision.decision; return d === 'kabul' || d === 'onay'; }
function rwRejected(v){ var d = v.decision && v.decision.decision; return d === 'red' || d === 'ret'; }
function rwGate(v){ return v.ok === true ? true : (v.ok === false ? false : null); }
function showRun(id, fromHash, retry){
  rwLeave(); RW.id = id; RW.filter = 'all'; RW.sel = ''; RW.data = null;
  RW_PAGES.forEach(function(y){ $('p-' + y).style.display = 'none'; $('t-' + y).classList.toggle('on', y === 'runs'); $('t-' + y).removeAttribute('aria-current'); });
  $('p-run').style.display = '';
  $('rwGrid').innerHTML = '<div class="skel"></div>'; $('rwInsp').innerHTML = '';
  if(location.hash !== '#run/' + id){ location.hash = 'run/' + id; }
  api('/api/run/' + encodeURIComponent(id)).then(function(r){
    if(r.error || !r.variants){ $('rwGrid').innerHTML = '<div class="rw-empty">' + esc(t('rw_missing')) + '</div>'; return; }
    RW.data = r; RW.sel = (r.variants[0] || {}).id || '';
    $('rwTitle').textContent = (r.brief && r.brief.game_name) || id;
    $('rwMeta').textContent = (r.module || '') + ' · ' + r.variants.length;
    $('rwCmp').onclick = function(){ rwStop(); openCompare(id); }; $('rwVid').onclick = function(){ rwStop(); openVideo(id); }; $('rwRep').onclick = function(){ rwStop(); report(id); };
    $('rwExp').onclick = function(){ dlApproved(id); };
    rwDraw(); rwThumbs();
  }).catch(function(){
    if(!retry){ setTimeout(function(){ if(RW.id === id && !RW.data){ showRun(id, true, true); } }, 800); }
    else { $('rwGrid').innerHTML = '<div class="rw-empty">' + esc(t('rw_missing')) + '</div>'; }
  });
}
function rwVis(v){
  var f = RW.filter;
  if(f === 'pass'){ return rwGate(v) === true; } if(f === 'fail'){ return rwGate(v) === false; } if(f === 'unch'){ return rwGate(v) === null; }
  if(f === 'app'){ return rwApproved(v); } if(f === 'und'){ return !v.decision; }
  return true;
}
function rwBadge(v){ var g = rwGate(v); return g === true ? '<span class="rw-b ok">' + esc(t('rw_g_ok')) + '</span>' : (g === false ? '<span class="rw-b no">' + esc(t('rw_f_fail')) + '</span>' : '<span class="rw-b un">' + esc(t('rw_f_unch')) + '</span>'); }
function rwFallback(v){ var th = v.theme || {}; return '<div class="rw-ph fb" style="background:' + esc(th.bg || '#222') + '"><i style="background:' + esc(th.accent || '#888') + '"></i><i style="background:' + esc(th.cta_bg || '#888') + '"></i></div>'; }
function rwThumb(v){ return '<div class="rw-ph"><img alt="" loading="lazy" src="/api/run/' + encodeURIComponent(RW.id) + '/thumb/' + encodeURIComponent(v.id) + '.jpg" data-v="' + esc(v.id) + '" onerror="rwThumbFail(this)"></div>'; }
function rwThumbFail(img){ var v = RW.data && RW.data.variants.filter(function(x){ return x.id === img.getAttribute('data-v'); })[0]; if(v){ img.parentNode.outerHTML = rwFallback(v).replace('class="rw-ph fb"', 'class="rw-ph fb" data-miss="' + esc(v.id) + '"'); } }
function rwThumbs(){
  clearInterval(RW.thumbTimer); RW.thumbTries = 0;
  api('/api/run/' + encodeURIComponent(RW.id) + '/thumbs', { method: 'POST' }).then(function(r){
    if(!r.missing){ return; }
    RW.thumbTimer = setInterval(function(){
      var miss = document.querySelectorAll('#rwGrid [data-miss]');
      if(!miss.length || ++RW.thumbTries > 60){ clearInterval(RW.thumbTimer); return; }
      miss.forEach(function(el){ var id = el.getAttribute('data-miss'), im = new Image(); im.onload = function(){ if(el.parentNode){ el.outerHTML = rwThumb({ id: id }); } }; im.src = '/api/run/' + encodeURIComponent(RW.id) + '/thumb/' + id + '.jpg?t=' + Date.now(); });
    }, 2500);
}).catch(function(){});
}
function rwDecide(vid, kind, ev){
  ev.stopPropagation();
  api('/api/tweak/decision', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ run_id: RW.id, variant: vid, decision: kind, note: '' }) }).then(function(r){
    if(!r.ok || !r.decisions){ return; }
    RW.data.variants.forEach(function(v){ v.decision = r.decisions[v.id] || v.decision || null; });
    rwDraw();
  }).catch(function(){});
}
function rwSelect(vid){ RW.sel = vid; rwDraw(true); var c = document.querySelector('.rw-card.sel'); if(c && c.scrollIntoView){ c.scrollIntoView({ block: 'nearest' }); } }
/* Run page keyboard shortcuts: J/K or arrows move, A approves, R rejects, E edits. Ignored while typing, in the Edit panel, or with a dialog open. */
document.addEventListener('keydown', function(e){
  if(e.metaKey || e.ctrlKey || e.altKey || !RW.data || $('p-run').style.display === 'none' || $('rwEdit').style.display !== 'none' || $('modal').classList.contains('on')){ return; }
  var tg = e.target && e.target.tagName; if(tg === 'INPUT' || tg === 'SELECT' || tg === 'TEXTAREA' || (e.target && e.target.isContentEditable)){ return; }
  var vis = RW.data.variants.filter(rwVis); if(!vis.length){ return; }
  var i = vis.map(function(v){ return v.id; }).indexOf(RW.sel), k = e.key.toLowerCase();
  if(k === 'k' || k === 'arrowright' || k === 'arrowdown'){ rwSelect(vis[Math.min(vis.length - 1, i + 1)].id); }
  else if(k === 'j' || k === 'arrowleft' || k === 'arrowup'){ rwSelect(vis[Math.max(0, i - 1)].id); }
  else if(i >= 0 && k === 'a'){ rwDecide(RW.sel, 'approved', { stopPropagation: function(){} }); }
  else if(i >= 0 && k === 'r'){ rwDecide(RW.sel, 'rejected', { stopPropagation: function(){} }); }
  else if(i >= 0 && k === 'e'){ rwEdit(); }
  else { return; }
  e.preventDefault();
});

function rwDraw(keepFrame){
  var vs = RW.data ? RW.data.variants : []; if(!RW.data){ return; }
  var counts = { all: vs.length, pass: 0, fail: 0, unch: 0, app: 0, und: 0 };
  vs.forEach(function(v){ var g = rwGate(v); if(g === true){ counts.pass++; } else if(g === false){ counts.fail++; } else { counts.unch++; } if(rwApproved(v)){ counts.app++; } if(!v.decision){ counts.und++; } });
  $('rwBar').innerHTML = ['all', 'pass', 'fail', 'unch', 'app', 'und'].map(function(f){ return '<button class="rw-f' + (RW.filter === f ? ' on' : '') + '" onclick="RW.filter=\'' + f + '\';rwDraw(true)">' + esc(t('rw_f_' + f)) + ' · ' + counts[f] + '</button>'; }).join('') + '<span class="rw-sp"></span><span class="hint" style="margin:0">' + esc(t('rw_passed', counts.pass, vs.length)) + '</span>';
  $('rwExp').textContent = t('rw_expn', counts.app); $('rwExp').disabled = !counts.app;
  var shown = vs.filter(rwVis);
  $('rwGrid').innerHTML = shown.length ? shown.map(function(v){
    var tag = (v.axes || []).join(' + ') || (v.id === 'v00' ? t('rw_base') : '');
    return '<div class="rw-card' + (RW.sel === v.id ? ' sel' : '') + '" role="listitem" tabindex="0" onkeydown="kbClick(event)" onclick="rwSelect(\'' + esc(v.id) + '\')">' + rwThumb(v) +
      '<div class="rw-row"><span class="rw-id">' + esc(v.id) + '</span>' + rwBadge(v) + '</div><div class="rw-tag">' + esc(tag) + '</div>' + (rwDiffBadge(v.id) ? '<div class="rw-row">' + rwDiffBadge(v.id) + '</div>' : '') +
      '<div class="rw-acts"><button class="a' + (rwApproved(v) ? ' on' : '') + '" aria-label="' + esc(t('rw_approve', v.id)) + '" onclick="rwDecide(\'' + esc(v.id) + '\',\'approved\',event)"><svg class="ic"><use href="#i-check"/></svg></button><button class="r' + (rwRejected(v) ? ' on' : '') + '" aria-label="' + esc(t('rw_reject', v.id)) + '" onclick="rwDecide(\'' + esc(v.id) + '\',\'rejected\',event)"><svg class="ic"><use href="#i-x"/></svg></button></div></div>';
  }).join('') : '<div class="rw-empty" style="grid-column:1/-1">' + esc(t('rw_empty')) + '</div>';
  rwInspect(keepFrame);
}
function rwInspect(keepFrame){
  var v = RW.data.variants.filter(function(x){ return x.id === RW.sel; })[0]; if(!v){ $('rwInsp').innerHTML = ''; return; }
  var dif = v.diff ? Object.keys(v.diff).map(function(k){ return '<div class="rw-v"><b>' + esc(k.replace('texts.', '').replace('theme.', '')) + '</b>: ' + esc(JSON.stringify(v.diff[k][1])) + '</div>'; }).join('') : '';
  var g = rwGate(v), gtxt = g === true ? t('rw_g_ok') : (g === false ? t('rw_g_fail', (v.failed || []).slice(0, 3).join(', ')) : t('rw_g_none'));
  var d = v.decision && v.decision.decision, dtxt = rwApproved(v) ? t('rw_dec_a') : (rwRejected(v) ? t('rw_dec_r') : (d === 'revize' ? t('rw_dec_o') : t('rw_dec_w')));
  var cur = $('rwFrame') && $('rwFrame').getAttribute('data-v');
  if(keepFrame && cur === v.id){
    $('rwInspMeta').innerHTML = rwInspMeta(v, dif, gtxt, dtxt); return;
  }
  $('rwInsp').innerHTML = '<div class="rw-phone"><iframe id="rwFrame" data-v="' + esc(v.id) + '" title="' + esc(v.id) + '" sandbox="allow-scripts"></iframe></div><div id="rwInspMeta">' + rwInspMeta(v, dif, gtxt, dtxt) + '</div>';
  setFrame($('rwFrame'), '/run/' + RW.id + '/variants/' + v.id + '.html');
}
/* Difficulty: bots play the variant's own level (studio/difficulty.py). Results live until the page is reloaded. */
var RW_DIFF = {};
function rwDiffKey(vid){ return RW.id + '/' + vid; }
function rwDiffHtml(v){
  var r = RW_DIFF[rwDiffKey(v.id)];
  var btns = '<div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap"><button class="sec sm" onclick="rwMeasure([\'' + esc(v.id) + '\'])">' + esc(t('rw_hard_one')) + '</button>' +
    (RW.data.variants.length > 1 ? '<button class="sec sm" onclick="rwMeasure(RW.data.variants.map(function(x){ return x.id; }))">' + esc(t('rw_hard_all')) + '</button>' : '') + '</div>';
  if(!r){ return '<div class="rw-v">' + esc(t('rw_hard_none')) + '</div>' + btns; }
  if(r === 'busy'){ return '<div class="rw-v">' + esc(t('rw_hard_busy')) + '</div>'; }
  if(!r.ok){ return '<div class="rw-v">' + esc(r.error || 'failed') + '</div>' + btns; }
  return '<div class="rw-v">' + rwDiffBadge(v.id) + '</div><div class="rw-v">' + esc(t('rw_hard_nums', r.random_win_pct, t(r.rl_win_pct >= 50 ? 'rw_hard_wins' : 'rw_hard_loses'), r.avg_duration_s, r.moves == null ? '—' : r.moves)) + '</div>' + btns;
}
function rwDiffBadge(vid){
  var r = RW_DIFF[rwDiffKey(vid)]; if(!r || r === 'busy' || !r.ok){ return ''; }
  return '<span class="rw-b" style="color:' + esc(r.verdict.color) + ';border:1px solid ' + esc(r.verdict.color) + '66">' + esc(t('band_' + r.verdict.band.toLowerCase().replace(/ /g, '_'))) + '</span>';
}
function rwMeasure(ids){
  var run = RW.id, queue = ids.slice();
  queue.forEach(function(vid){ RW_DIFF[run + '/' + vid] = 'busy'; });
  rwDraw(true);
  (function next(){
    var vid = queue.shift(); if(!vid){ return; }
    api('/api/run/' + encodeURIComponent(run) + '/config/' + encodeURIComponent(vid)).then(function(c){
      return api('/api/tweak/rl-balance', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ config: c.config || c, action: 'eval' }) });
    }).catch(function(e){ return { ok: false, error: String(e) }; }).then(function(r){
      RW_DIFF[run + '/' + vid] = r;
      if(RW.id === run){ rwDraw(true); }
      next();
    });
  })();
}
function rwInspMeta(v, dif, gtxt, dtxt){
  return '<div class="rw-row"><b style="font-size:14px">' + esc(v.id) + '</b>' + rwBadge(v) + '</div>' +
    '<div class="rw-k">' + esc(t('rw_diff')) + '</div>' + (dif || '<div class="rw-v">' + esc(t('rw_base')) + '</div>') +
    '<div class="rw-k">' + esc(t('rw_gates')) + '</div><div class="rw-v">' + esc(gtxt) + '</div>' +
    '<div class="rw-k">' + esc(t('rw_hard')) + '</div>' + rwDiffHtml(v) +
    '<div class="rw-k">' + esc(t('rw_decision')) + '</div><div class="rw-v">' + esc(dtxt) + '</div>' +
    '<div style="display:flex;gap:6px;margin-top:12px;flex-wrap:wrap"><a href="/run/' + encodeURIComponent(RW.id) + '/variants/' + encodeURIComponent(v.id) + '.html" target="_blank" rel="noopener"><button class="sec sm">' + esc(t('rw_open')) + '</button></a><button class="sec sm" onclick="rwEdit()">' + esc(t('rw_edit')) + '</button></div>';
}
function rwEdit(){ rwStop(); openTweaker(RW.id, RW.sel); }
window.addEventListener('hashchange', function(){
  var h = location.hash.slice(1);
  if(h.indexOf('run/') !== 0 && rwDirty() && !confirm(t('rw_unsaved'))){ location.hash = 'run/' + RW.id; return; }
  if(h.indexOf('run/') === 0){ var id = h.slice(4); if(RW.id !== id || $('p-run').style.display === 'none'){ showRun(id, true); } }
  else if(RW_PAGES.indexOf(h) >= 0 && $('p-' + h).style.display === 'none'){ tab(h); }
  if(h.indexOf('run/') !== 0){ rwLeave(); }
});
/* ---- Live No-Code Polish Tweaker ---- */
var TW_CFG = null, TW_HTML = '', TW_RUN = '', TW_VID = '', TW_DECS = {}, TW_DEV = 'pp';
function twSetDev(k){
  TW_DEV = k;
  var specs = { pp: [390, 806, 330, 682], pl: [806, 390, 620, 300], tp: [768, 1024, 460, 613], tl: [1024, 768, 620, 465] };
  var sp = specs[k] || specs.pp;
  var maxW = Math.max(300, Math.floor(window.innerWidth * 0.48));
  var maxH = Math.max(260, Math.floor(window.innerHeight * 0.74));
  var fit = Math.min(1, maxW / sp[2], maxH / sp[3]);
  var dw = Math.round(sp[2] * fit), dh = Math.round(sp[3] * fit);
  var ph = $('twPhone'), fr = $('twFrame'), wr = $('twWrap');
  if(ph){ ph.style.width = dw + 'px'; ph.style.height = dh + 'px'; }
  if(fr){ fr.style.width = sp[0] + 'px'; fr.style.height = sp[1] + 'px'; fr.style.transform = 'scale(' + (dw / sp[0]).toFixed(4) + ')'; }
  if(wr){ wr.style.gridTemplateColumns = window.innerWidth <= 900 ? 'minmax(0,1fr)' : (dw + 18) + 'px minmax(0,1fr)'; }
  document.querySelectorAll('#twDevs button').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-td') === k); });
}
function twSyncDecBadge(){
  var b = $('twDecBadge'), n = $('twDecNote');
  if(!b){ return; }
  var d = TW_DECS[TW_VID];
  if(d && d.decision === 'onay'){
    b.textContent = '✓ Approved'; b.style.background = '#22c55e26'; b.style.color = '#7fc08e'; b.style.border = '1px solid #22c55e66';
    if(n) n.value = d.note || '';
  } else if(d && d.decision === 'red'){
    b.textContent = '✗ Rejected'; b.style.background = '#ef444426'; b.style.color = '#e57a6e'; b.style.border = '1px solid #ef444466';
    if(n) n.value = d.note || '';
  } else {
    b.textContent = 'Pending review'; b.style.background = 'rgba(163,157,144,.18)'; b.style.color = 'var(--mut)'; b.style.border = '1px solid transparent';
    if(n) n.value = '';
  }
}
function twApprovedCount(){ return Object.keys(TW_DECS || {}).filter(function(k){ var d = TW_DECS[k].decision; return d === 'onay' || d === 'kabul'; }).length; }
function twSyncAppr(){
  var b = $('twApprBtn'); if(!b){ return; }
  var n = twApprovedCount();
  b.textContent = t('appr_btn', n); b.disabled = !n; b.title = n ? t('appr_tip') : t('appr_none');
}
function dlApproved(runId){
  location.href = '/api/run/' + encodeURIComponent(runId) + '/export-approved';
}
function twDecide(decision){
  if(!TW_RUN || !TW_VID){ return; }
  api('/api/tweak/decision', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ run_id: TW_RUN, variant: TW_VID, decision: decision, note: ($('twDecNote') && $('twDecNote').value) || '' })
  }).then(function(r){
    if(r.ok && r.decisions){ TW_DECS = r.decisions; twSyncDecBadge(); twSyncAppr(); refresh(); }
  });
}
var CMP = { run: '', active: '' };
function cmpThumb(k){ var im = $('cmpT' + k), v = $('cmp' + k).value; im.style.display = ''; im.onerror = function(){ im.style.display = 'none'; }; im.src = '/api/run/' + encodeURIComponent(CMP.run) + '/thumb/' + encodeURIComponent(v) + '.jpg'; }
function cmpBlank(f){ if(f){ f.removeAttribute('srcdoc'); f.src = 'about:blank'; } }
function cmpFreeze(k){ cmpBlank($('cmpF' + k)); if($('cmpO' + k)){ $('cmpO' + k).style.display = ''; } if(CMP.active === k){ CMP.active = ''; } }
function cmpLoad(k){
  var f = $('cmpF' + k), v = $('cmp' + k).value, tok = (CMP.tok = (CMP.tok || 0) + 1); f['_tok'] = tok;
  fetch('/run/' + CMP.run + '/variants/' + v + '.html', { cache: 'no-store' }).then(function(r){ return r.ok ? r.text() : Promise.reject(r.status); })
    .then(function(h){ if(CMP.active === k && f['_tok'] === tok){ f.srcdoc = h; } }).catch(function(){});
}
function cmpPlay(k){
  var o = k === 'A' ? 'B' : 'A'; cmpFreeze(o); CMP.active = k;
  $('cmpO' + k).style.display = 'none'; cmpLoad(k);
}
function cmpChange(k){ if(CMP.active === k){ cmpLoad(k); } else { cmpThumb(k); } }
function openCompare(runId){
  api('/api/run/' + runId).then(function(r){
    var vs = r.variants || [];
    if(!vs.length){ modal('<h2>A/B Compare</h2><p class="s">No variants found.</p>'); return; }
    var vA = vs[0].id, vB = (vs[1] || vs[0]).id;
    var opts = function(sel){ return vs.map(function(v){ return '<option value="' + esc(v.id) + '"' + (v.id === sel ? ' selected' : '') + '>' + esc(v.id) + (v.ok ? ' ✓' : (v.ok === null ? ' ?' : '')) + '</option>'; }).join(''); };
    modal('<div style="width:min(860px,94vw)"><div style="display:flex;justify-content:space-between;align-items:center;gap:10px;padding-right:28px;margin-bottom:4px"><h2 style="margin:0">Side-by-Side A/B Compare — ' + esc((r.brief || {}).game_name || runId) + '</h2><button class="sec sm" onclick="openTweaker(\'' + esc(runId) + '\')">← Back to Studio</button></div>' +
      '<p class="s">Tap a phone to play it; the other one stops, so only one plays sound at a time. Pick the winner for your UA campaign.</p>' +
      '<div class="cmp-grid" style="display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:10px">' +
        '<div style="display:flex;flex-direction:column;align-items:center;gap:8px">' +
          '<div style="display:flex;gap:8px;align-items:center;width:100%;justify-content:center"><select id="cmpA" style="width:auto" onchange="cmpChange(\'A\')">' + opts(vA) + '</select>' +
          '<button class="primary" style="padding:5px 12px;font-size:12px" onclick="cmpPick(\'' + esc(runId) + '\',$(\'cmpA\').value,\'cmpMsgA\')">✓ Pick winner</button></div>' +
          '<div class="phone cmp-ph" id="cmpPA" style="width:270px;height:558px"><iframe id="cmpFA" sandbox="allow-scripts" style="width:390px;height:806px;transform:scale(0.692)"></iframe><button type="button" class="cmp-ov" id="cmpOA" onclick="cmpPlay(\'A\')" aria-label="Play"><img alt="" id="cmpTA"><span>Play</span></button></div>' +
          '<span id="cmpMsgA" class="hint" style="margin:0;color:#7fc08e;font-weight:700"></span></div>' +
        '<div style="display:flex;flex-direction:column;align-items:center;gap:8px">' +
          '<div style="display:flex;gap:8px;align-items:center;width:100%;justify-content:center"><select id="cmpB" style="width:auto" onchange="cmpChange(\'B\')">' + opts(vB) + '</select>' +
          '<button class="primary" style="padding:5px 12px;font-size:12px" onclick="cmpPick(\'' + esc(runId) + '\',$(\'cmpB\').value,\'cmpMsgB\')">✓ Pick winner</button></div>' +
          '<div class="phone cmp-ph" id="cmpPB" style="width:270px;height:558px"><iframe id="cmpFB" sandbox="allow-scripts" style="width:390px;height:806px;transform:scale(0.692)"></iframe><button type="button" class="cmp-ov" id="cmpOB" onclick="cmpPlay(\'B\')" aria-label="Play"><img alt="" id="cmpTB"><span>Play</span></button></div>' +
          '<span id="cmpMsgB" class="hint" style="margin:0;color:#7fc08e;font-weight:700"></span></div>' +
      '</div></div>');
    CMP = { run: runId, active: '' }; cmpThumb('A'); cmpThumb('B');
  });
}
function cmpPick(runId, vid, msgId){
  api('/api/tweak/decision', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ run_id: runId, variant: vid, decision: 'approved', note: 'Picked in Side-by-Side A/B Compare' })
  }).then(function(r){
    if(r.ok && r.decisions){ TW_DECS = r.decisions; }
    if(r.ok && $(msgId)){ $(msgId).textContent = '✓ ' + vid + ' Approved as Winner!'; refresh(); }
  });
}
/* Edit panel: the panel is built from long English strings; in Turkish mode exact texts are mapped through this table (also for texts the panel sets later). Data values (pack names, scenes, styles, languages) are left as they are. */
var TW_TR = {
 'Game art — change one part at a time':'Oyun görselleri: parça parça değiştir', 'Change':'Değiştir', 'built-in':'hazır çizim', '3D model':'3D model',
 '← Variants':'← Varyantlar', 'Pending review':'İnceleme bekliyor', 'Approved':'Onaylandı', 'Rejected':'Reddedildi', '✓ Approve':'✓ Onayla', '✗ Reject':'✗ Reddet',
 'Variant':'Varyant', 'Export Target':'Dışa aktarma hedefi', 'All 6 Networks + RL (.zip)':'6 ağın hepsi + RL (.zip)', 'Standalone HTML':'Tek başına HTML',
 'Content — title, CTA, hook, win text':'İçerik: başlık, CTA, kanca, kazanma metni', 'Title':'Başlık', 'CTA':'CTA', 'Hook':'Kanca', 'Win text':'Kazanma metni',
 'Look & sound — pack, mascot, style, language, music, palette':'Görünüm ve ses: paket, maskot, stil, dil, müzik, palet',
 'Asset Pack (2D / 3D .glb & Audio)':'Varlık paketi (2D / 3D .glb ve ses)', 'None (built-in art)':'Yok (yerleşik görsel)', 'Character / Mascot (2D AI)':'Karakter / maskot (2D YZ)', 'AI Pack Mascot':'Paket maskotu (YZ)', 'None':'Yok',
 'Style':'Stil', 'Language':'Dil', 'Sound':'Ses', 'On':'Açık', 'Off':'Kapalı', 'Music Theme':'Müzik teması', 'Auto (pack or synth)':'Otomatik (paket veya sentez)', 'Pack Music (uploaded)':'Paket müziği (yüklenen)',
 'Scene (fallback)':'Sahne (yedek)', 'Palette':'Palet', 'Details — gameplay sliders and difficulty':'Ayrıntılar: oynanış kaydırıcıları ve zorluk',
 'Difficulty':'Zorluk', 'Measure':'Ölç', 'Too Long':'Çok uzun', 'Too Hard':'Çok zor', 'Easy':'Kolay', 'Sweet Spot':'İdeal nokta', 'Hard':'Zor', 'Balanced':'Dengeli',
 'Casual player':'Acemi oyuncu', 'Careful player':'Dikkatli oyuncu', 'Time to finish':'Bitirme süresi', 'Moves':'Hamle', 'Local AI & QA':'Yerel YZ ve kalite kontrol', '100% Local · $0':'%100 yerel · 0 $',
 'QA checks':'Kalite kontrolleri', 'VLM Visual QA':'VLM görsel kontrol', 'Fix Assets':'Varlıkları onar', '4 UA Hooks (A/B)':'4 UA kancası (A/B)',
 'VLM Visual QA is advisory.':'VLM görsel kontrol yalnızca tavsiye niteliğindedir.', 'not reliably':'güvenilir biçimde değil',
 'Update preview':'Önizlemeyi güncelle', 'Save ▾':'Kaydet ▾', 'Save as New Variant (A/B)':'Yeni varyant olarak kaydet (A/B)', 'Export':'Dışa aktar',
 'Phone Portrait (9:16)':'Telefon dikey (9:16)', 'Phone Landscape (16:9)':'Telefon yatay (16:9)', 'Tablet Portrait (3:4)':'Tablet dikey (3:4)', 'Tablet Landscape (4:3)':'Tablet yatay (4:3)',
 'Review note (optional)':'İnceleme notu (isteğe bağlı)', 'Primary BG':'Ana arka plan', 'Accent':'Vurgu', 'CTA BG':'CTA arka planı',
 'Check the selected asset pack for shadows, loose specks, bad framing and low contrast, and repair them':'Seçili paketi gölge, dağınık lekeler, kötü kadraj ve düşük kontrast için tara ve onar',
 'Saving…':'Kaydediliyor…', 'Saving as new variant…':'Yeni varyant olarak kaydediliyor…', 'Running 36 headless Chrome strict gates…':'36 katı kapı başsız Chrome ile çalışıyor…',
 'Packaging 6 Ad Networks + RL report (.zip)…':'6 reklam ağı + RL raporu paketleniyor (.zip)…', 'Generating n8n workflow JSON…':'n8n iş akışı JSON\'u üretiliyor…',
 '✓ Downloaded n8n Workflow JSON (ready for Import from File)':'✓ n8n iş akışı JSON\'u indirildi (Dosyadan içe aktar ile kullanıma hazır)',
 'Playing the level…':'Seviye oynanıyor…', 'Press Measure: bots play this level and report who wins.':'Ölç\'e bas: botlar bu seviyeyi oynayıp kimin kazandığını söyler.', 'Settings changed. Press Measure to play the level again.':'Ayarlar değişti. Yeniden oynatmak için Ölç\'e bas.', 'Render error':'Oluşturma hatası',
 'Repair automatically':'Otomatik onar', '↩ Restore original':'↩ Orijinali geri yükle', 'Keep the original':'Orijinali koru', 'Use this':'Bunu kullan', 'Fixing…':'Onarılıyor…', 'Auto-Fix with AI':'YZ ile otomatik onar',
 'Describe the sprite first':'Önce görseli tarif et',
 'Measured on 108 test ads (experiment 012): it flags a missing (12/12) or off-screen (12/12) CTA, but':'108 test reklamında ölçüldü (deney 012): eksik (12/12) veya ekran dışı (12/12) CTA\'yı yakalar, ama',
 'a covered (5/12), washed-out (1/12) or tiny (0/12) one. A PASS is not a readability check; the gate QA decides.':'örtülü (5/12), solmuş (1/12) veya küçük (0/12) olanı güvenilir yakalamaz. GEÇTİ bir okunabilirlik kontrolü değildir; karar kapı kontrolündedir.'
};
var TW_TR_PRE = [['Error: ', 'Hata: '], ['✓ Saved as ', '✓ Kaydedildi: '], ['Overwrite current (', 'Mevcut olanın üzerine yaz (']];
function twTrStr(x){
  var k = x.trim(); if(!k){ return x; }
  var r = TW_TR[k]; if(r){ return x.replace(k, r); }
  for(var i = 0; i < TW_TR_PRE.length; i++){ if(k.indexOf(TW_TR_PRE[i][0]) === 0){ return x.replace(TW_TR_PRE[i][0], TW_TR_PRE[i][1]); } }
  return x;
}
function twTr(root){
  if(LANG !== 'tr' || !root){ return; }
  if(root.nodeType === 3){ var v = twTrStr(root.nodeValue); if(v !== root.nodeValue){ root.nodeValue = v; } return; }
  if(root.nodeType !== 1){ return; }
  var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n, list = [];
  while((n = w.nextNode())){ list.push(n); }
  list.forEach(function(x){ var v = twTrStr(x.nodeValue); if(v !== x.nodeValue){ x.nodeValue = v; } });
  [root].concat([].slice.call(root.querySelectorAll('[placeholder],[title]'))).forEach(function(e){
    ['placeholder', 'title'].forEach(function(a){ var v = e.getAttribute && e.getAttribute(a); if(v){ var r = twTrStr(v); if(r !== v){ e.setAttribute(a, r); } } });
  });
}
document.addEventListener('DOMContentLoaded', function(){
  var h = $('rwEdit'); if(!h || !window.MutationObserver){ return; }
  new MutationObserver(function(ms){
    if(LANG !== 'tr'){ return; }
    ms.forEach(function(m){
      if(m.type === 'characterData'){ twTr(m.target); }
      else { [].forEach.call(m.addedNodes, twTr); if(m.target.nodeType === 1 && m.addedNodes.length === 0){ return; } }
    });
  }).observe(h, { childList: true, subtree: true, characterData: true });
});
function openTweaker(runId, vid){
  TW_RUN = runId;
  api('/api/run/' + runId).then(function(r){
    TW_DECS = r.decisions || {};
    var vs = r.variants || [];
    if(!vs.length){ return; }
    var opts = vs.map(function(v){ return '<option value="' + esc(v.id) + '">' + esc(v.id) + '</option>'; }).join('');
    var projName = (r.brief && r.brief.game_name) || runId;
    var host = $('rwEdit'); if(!host){ return; }
    $('rwBar').style.display = 'none'; $('p-run').classList.add('editing'); document.querySelector('#p-run .rw-body').style.display = 'none'; host.style.display = '';
    host.innerHTML = '<div id="twModal"><div class="rw-edh"><button class="rw-back" onclick="rwEditClose()">' + esc(t('rw_editback')) + '</button><span class="rw-edt">' + esc(t('rw_editing', projName)) + '</span></div>' +
      '<div class="tw-wrap" id="twWrap"><div style="display:flex;flex-direction:column;align-items:center">' +
        '<div id="twDevs" style="display:flex;gap:4px;margin-bottom:8px;flex-wrap:wrap;justify-content:center">' +
          '<button class="sec sm on" data-td="pp" onclick="twSetDev(\'pp\')" title="Phone Portrait (9:16)">9:16</button>' +
          '<button class="sec sm" data-td="pl" onclick="twSetDev(\'pl\')" title="Phone Landscape (16:9)">16:9</button>' +
          '<button class="sec sm" data-td="tp" onclick="twSetDev(\'tp\')" title="Tablet Portrait (3:4)">3:4</button>' +
          '<button class="sec sm" data-td="tl" onclick="twSetDev(\'tl\')" title="Tablet Landscape (4:3)">4:3</button>' +
        '</div>' +
        '<div class="phone" id="twPhone" style="width:330px;height:682px"><iframe id="twFrame" style="width:390px;height:806px;transform:scale(0.846)"></iframe></div>' +
        '<div id="twSize" class="hint" style="text-align:center"></div></div>' +
      '<div class="tw-form">' +
      '<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding:8px 10px;border-radius:10px;background:var(--surf);border:1px solid var(--line);margin-bottom:8px">' +
        '<span id="twDecBadge" style="font-size:11px;font-weight:800;padding:2px 9px;border-radius:999px;background:rgba(163,157,144,.18);color:var(--mut)">Pending review</span>' +
        '<input id="twDecNote" placeholder="Review note (optional)" style="flex:1;min-width:120px;padding:4px 8px;font-size:12px;margin:0">' +
        '<button class="sec" style="padding:4px 10px;font-size:11px;border-color:#22c55e66;color:#7fc08e" onclick="twDecide(\'approved\')">✓ Approve</button>' +
        '<button class="sec" style="padding:4px 10px;font-size:11px;border-color:#ef444466;color:#e57a6e" onclick="twDecide(\'rejected\')">✗ Reject</button>' +
      '</div>' +
      '<div class="row2"><div><label>Variant</label><select id="twVar" onchange="twSwitch(this.value)">' + opts + '</select></div>' +
      '<div><label>Export Target</label><select id="twNet"><option value="all_zip">All 6 Networks + RL (.zip)</option><option value="raw" selected>Standalone HTML</option><option value="applovin">AppLovin MAX</option><option value="unity">Unity Ads</option><option value="ironsource">IronSource / LevelPlay</option><option value="meta">Meta (Facebook)</option><option value="google">Google Ads</option><option value="mintegral">Mintegral</option></select></div></div>' +
      '<details class="twgrp" open><summary>Content — title, CTA, hook, win text</summary>' +
      '<div class="row2"><div><label>Title</label><input id="twTitle" oninput="twDeb()"></div><div><label>CTA</label><input id="twCta" oninput="twDeb()"></div></div>' +
      '<div class="row2"><div><label>Hook</label><input id="twHook" oninput="twDeb()"></div><div><label>Win text</label><input id="twWin" oninput="twDeb()"></div></div>' +
      '</details>' +
      '<details class="twgrp"><summary>Look &amp; sound — pack, mascot, style, language, music, palette</summary>' +
      '<div class="row2"><div><label>Asset Pack (2D / 3D .glb &amp; Audio)</label><select id="twPack" onchange="twOnPack()"></select></div>' +
      '<div><label>Character / Mascot (2D AI)</label><select id="twChar" onchange="twRender()"><option value="pack">AI Pack Mascot</option><option value="fox">Fox (AI)</option><option value="cat">Cat (AI)</option><option value="bear">Bear (AI)</option><option value="knight">Knight (AI)</option><option value="robot">Robot (AI)</option><option value="alien">Alien (AI)</option><option value="blob">Blob (AI)</option><option value="none">None</option></select></div></div>' +
      '<div class="row3"><div><label>Style</label><select id="twStyle" onchange="twRender()"><option value="polished">polished</option><option value="jelly">jelly</option><option value="chunky">chunky</option></select></div>' +
      '<div><label>Language</label><select id="twLang" onchange="twOnLang()"><option value="en">English</option><option value="tr">Türkçe</option><option value="es">Español</option><option value="de">Deutsch</option></select></div>' +
      '<div><label>Sound</label><select id="twSound" onchange="twRender()"><option value="1">On</option><option value="0">Off</option></select></div></div>' +
      '<div class="row3"><div><label>Music Theme</label><select id="twMusic" onchange="twRender()"><option value="auto">Auto (pack or synth)</option><option value="pack">Pack Music (uploaded)</option><option value="royal_harp">Royal Harp</option><option value="cozy_ukulele">Cozy Ukulele</option><option value="dungeon_tension">Dungeon Tension</option><option value="arcade_rush">Arcade Rush</option><option value="off">Off</option></select></div>' +
      '<div><label>Scene (fallback)</label><select id="twScene" onchange="twRender()"><option value="castle">castle</option><option value="candy">candy</option><option value="forest">forest</option><option value="ocean">ocean</option><option value="space">space</option><option value="desert">desert</option><option value="city">city</option><option value="none">none</option></select></div>' +
      '<div><label>Palette <small id="twConBadge" style="color:#4c9a5f;font-weight:700">WCAG AA ✓</small></label><div style="display:flex;gap:6px"><input type="color" id="twBg" title="Primary BG" onchange="twRender()"><input type="color" id="twAcc" title="Accent" onchange="twRender()"><input type="color" id="twCtaBg" title="CTA BG" onchange="twRender()"></div></div></div>' +
      '<div id="twSlots"></div>' +
      '</details>' +
      '<details class="twgrp" id="twAdv"><summary>Details — gameplay sliders and difficulty</summary>' + '<div id="twParams" class="row3" style="margin-top:8px;gap:10px"></div>' +
      '<div id="twRlBox" style="margin-top:12px;padding:12px 14px;border:1px solid var(--line);border-radius:14px;background:rgba(29,27,23,.38)">' +
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">' +
          '<div style="font-weight:700;font-size:13px;display:flex;align-items:center;gap:8px">Difficulty <span id="twRlBadge" style="font-size:11px;padding:2px 9px;border-radius:999px;background:rgba(163,157,144,.18);color:var(--mut)">Not evaluated</span></div>' +
          '<div style="display:flex;gap:5px;flex-wrap:wrap">' +
            '<button class="primary" style="padding:4px 9px;font-size:11px" id="twRlMeasureBtn" onclick="twRlRun(\'eval\')">Measure</button>' +
            '<button class="sec" style="padding:4px 9px;font-size:11px" id="twRlEasyBtn" onclick="twRlRun(\'auto\',\'easy\')">Easy</button>' +
            '<button class="sec" style="padding:4px 9px;font-size:11px" id="twRlAutoBtn" onclick="twRlRun(\'auto\',\'sweet_spot\')">Sweet Spot</button>' +
            '<button class="sec" style="padding:4px 9px;font-size:11px;border-color:#ef444466;color:#eeaaa0" id="twRlHardBtn" onclick="twRlRun(\'auto\',\'hard\')">Hard</button>' +
          '</div>' +
        '</div>' +
        '<div id="twRlMetrics" style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:10px">' +
          '<div style="padding:8px;border-radius:10px;background:rgba(255,255,255,.04);text-align:center"><div style="font-size:11px;color:var(--mut);text-transform:uppercase">Casual player</div><div id="twRlRand" style="font-size:16px;font-weight:800;margin-top:2px">—</div></div>' +
          '<div style="padding:8px;border-radius:10px;background:rgba(255,255,255,.04);text-align:center"><div style="font-size:11px;color:var(--mut);text-transform:uppercase">Careful player</div><div id="twRlQ" style="font-size:16px;font-weight:800;margin-top:2px">—</div></div>' +
          '<div style="padding:8px;border-radius:10px;background:rgba(255,255,255,.04);text-align:center"><div style="font-size:11px;color:var(--mut);text-transform:uppercase">Time to finish</div><div id="twRlDur" style="font-size:16px;font-weight:800;margin-top:2px">—</div></div>' +
          '<div style="padding:8px;border-radius:10px;background:rgba(255,255,255,.04);text-align:center"><div style="font-size:11px;color:var(--mut);text-transform:uppercase">Moves</div><div id="twRlGap" style="font-size:16px;font-weight:800;margin-top:2px">—</div></div>' +
        '</div>' +
        '<div id="twRlBars" style="margin-top:8px;display:none">' +
          '<div style="height:6px;border-radius:999px;background:rgba(255,255,255,.08);overflow:hidden;position:relative">' +
            '<div id="twRlBarQ" style="position:absolute;left:0;top:0;bottom:0;background:var(--ok);width:0%;transition:width .35s"></div>' +
            '<div id="twRlBarR" style="position:absolute;left:0;top:0;bottom:0;background:#c98a1b;width:0%;transition:width .35s;opacity:.85"></div>' +
          '</div>' +
        '</div>' +
        '<div id="twRlMsg" class="hint" style="margin:7px 0 0;font-size:11px">Press Measure: bots play this level and report who wins.</div>' +
      '</div>' +
      '</details>' +
      '<div id="twAiCard" style="margin-top:10px;padding:11px 13px;border-radius:14px;border:1px solid var(--line);background:var(--surf)">' +
        '<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">' +
          '<div style="display:flex;align-items:center;gap:7px"><b style="font-size:12px">Local AI &amp; QA</b><span id="twAiTag" style="font-size:11px;padding:2px 8px;border-radius:999px;font-weight:700;background:var(--ok-bg);color:var(--ok)">100% Local · $0</span></div>' +
          '<div style="display:flex;gap:5px;flex-wrap:wrap">' +
            '<button class="sec" id="twQaBtn" style="padding:4px 10px;font-size:11px" onclick="twRunQA()">QA checks</button>' +
            '<button class="sec" id="twVlmBtn" style="padding:4px 10px;font-size:11px" onclick="twRunVlmQA()">VLM Visual QA</button>' +
            '<button class="sec" id="twAfBtn" style="padding:4px 10px;font-size:11px" onclick="twScanAssets()" title="Check the selected asset pack for shadows, loose specks, bad framing and low contrast, and repair them">Fix Assets</button>' +
            '<button class="sec" id="twHookBtn" style="padding:4px 10px;font-size:11px" onclick="twGenAiHooks()">4 UA Hooks (A/B)</button>' +
          '</div>' +
        '</div>' +
        '<div id="twQaBadge" style="margin-top:6px;font-size:11px;font-weight:700"></div>' +
        '<div id="twVlmNote" class="hint" style="margin:6px 0 0;font-size:11px"><b>VLM Visual QA is advisory.</b> Measured on 108 test ads (experiment 012): it flags a missing (12/12) or off-screen (12/12) CTA, but <b>not reliably</b> a covered (5/12), washed-out (1/12) or tiny (0/12) one. A PASS is not a readability check; the gate QA decides.</div>' +
        '<div id="twAssetFix" style="margin-top:8px;display:none"></div>' +
        '<div id="twAiOut" style="margin-top:8px;display:none"></div>' +
      '</div>' +
      '<div class="err" id="twErr"></div>' +
      '<div style="margin-top:12px;display:flex;gap:7px;flex-wrap:wrap;align-items:center">' +
        '<button class="primary" onclick="twRender()">Update preview</button>' +
        '<span style="position:relative;display:inline-block">' +
          '<button class="sec" id="twSaveBtn" onclick="event.stopPropagation();$(\'twSavePop\').style.display=$(\'twSavePop\').style.display===\'flex\'?\'none\':\'flex\'">Save ▾</button>' +
          '<div id="twSavePop" style="display:none;position:absolute;bottom:calc(100% + 6px);left:0;min-width:210px;flex-direction:column;gap:4px;padding:6px;border-radius:10px;background:var(--card);border:1px solid var(--line2);box-shadow:0 10px 26px rgba(0,0,0,.45);z-index:60">' +
            '<button class="sec" style="width:100%;justify-content:flex-start;border:none;font-size:12px;color:#f08a5d" onclick="$(\'twSavePop\').style.display=\'none\';twSave(true)">Save as New Variant (A/B)</button>' +
            '<button class="sec" style="width:100%;justify-content:flex-start;border:none;font-size:12px" onclick="$(\'twSavePop\').style.display=\'none\';twSave(false)">Overwrite current (<span id="twSaveCur">' + esc(vs[0].id) + '</span>)</button>' +
          '</div>' +
        '</span>' +
        '<button class="sec" id="twZipBtn" onclick="twDownload()">Export</button>' +
        '<button class="sec" id="twN8nBtn" onclick="twExportN8n()">n8n JSON</button>' +
        '<span id="twSaveMsg" class="hint" style="margin:0"></span>' +
      '</div>' +
      '</div></div></div>';
    var first = vid && vs.some(function(v){ return v.id === vid; }) ? vid : vs[0].id;
    $('twVar').value = first; twLoad(first);
  });
}
var TW_T = null;
function twDeb(){ clearTimeout(TW_T); TW_T = setTimeout(twRender, 280); }
var TW_BOUNDS = { size:[5,8], goal_lines:[2,6], prefill:[0.05,0.4], slack:[1,8], moves:[5,20], goal:[90,600], ice:[0,12], crates:[0,8], colors:[3,8], capacity:[3,5], empty:[1,3], target:[3,7], items:[4,14], level:[1,99], racks:[5,10], mystery:[0,12], goal_cash:[80,360], unlock_cost:[30,120], carry_cap:[3,8], speed:[1,3], time_limit_s:[15,45] };
var TW_BOUNDS_MOD = { merge_up: { intro:[0,1] }, match3: { intro:[0,1] }, block_blast: { intro:[0,1] }, bottle_sort: { pours:[0,30], intro:[0,1], liquid:[0,1] }, cannon_smash: { towers:[1,3], cols:[2,9], rows:[3,9], shots:[2,30], goal:[50,100], stone:[0,4], bars:[0,4], jars:[0,10], layout:[0,8], env:[0,1], intro:[0,1], cannon_turn:[0,7] } };   /* module-specific spacing: must not collide with 'goal' (score) in the shared table */
var TW_FIT = { cannon_smash: function(p){ var changed = false, cells = function(){ return p.towers * p.cols * p.rows; }, heavy = function(){ return p.stone * 2 + p.bars * 3 + p.jars; };
  while(p.towers * p.cols + p.towers - 1 > 14 && p.cols > 2){ p.cols--; changed = true; }
  ['jars', 'bars', 'stone'].forEach(function(k){ while(heavy() > cells() * 0.75 && p[k] > 0){ p[k]--; changed = true; } });
  return changed; } };   /* if extra is added, fit to board: excess is automatically reduced */
var TW_ORIG_TEXTS = null, TW_ORIG_LANG = 'en';
/* sliders whose numbers mean something else get the name next to the value */
var TW_ADDED = { cannon_smash: { intro: 1, cannon_turn: 0 }, bottle_sort: { pours: 0, intro: 0, liquid: 0 }, block_blast: { intro: 0 }, match3: { intro: 0 }, merge_up: { intro: 0 } };
var TW_OWN_ART = { cannon_smash: 1 };   // games whose pack holds scene art, not a mascot
var TW_NAMES = { merge_up: { intro: ['off', 'on'] }, match3: { intro: ['off', 'on'] }, bottle_sort: { intro: ['off', 'on'], liquid: ['pictures', 'smooth'] }, block_blast: { intro: ['off', 'on'] }, cannon_smash: { layout: ['auto', 'full towers', 'columns', 'bridge', 'pyramid', 'wall', 'cans', 'castle', 'rings'], env: ['meadow', 'snow'], intro: ['off', 'on'], cannon_turn: ['0°', '45°', '90°', '135°', '180°', '225°', '270°', '315°'] } };
function twValName(module, k, v){ var n = (TW_NAMES[module] || {})[k]; return n && n[v] !== undefined ? v + ' · ' + n[v] : String(v); }
/* Replaceable art of a game (pictures and 3D models), one tile each. The first change copies the pack, so other variants keep theirs. */
function twSlots(){
  var box = $('twSlots'); if(!box || !TW_CFG){ return; }
  var module = TW_CFG.module, pack = $('twPack').value || '';
  api('/api/pack-slots?module=' + encodeURIComponent(module) + '&pack=' + encodeURIComponent(pack)).then(function(r){ twSlotsDraw((r && r.slots) || [], pack); });
}
function twSlotsDraw(slots, pack){
  var box = $('twSlots'); if(!box){ return; }
  if(!slots.length){ box.innerHTML = ''; return; }
  box.innerHTML = '<label style="margin-top:10px">Game art — change one part at a time</label>' +
    '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:6px">' + slots.map(function(x){
      var thumb = x.asset && x.kind === 'image' ? '<img alt="" src="/asset/' + esc(pack) + '/' + x.asset + '?t=' + x.asset + '" style="width:100%;height:46px;object-fit:contain">'
        : '<div style="height:46px;display:flex;align-items:center;justify-content:center;font-size:11px;color:var(--mut)">' + (x.asset ? '3D model' : 'built-in') + '</div>';
      return '<div style="border:1px solid var(--line);border-radius:10px;padding:5px;text-align:center">' + thumb + '<div style="font-size:11px;margin:3px 0">' + esc(x.name) + '</div>' +
        '<label class="sec" style="display:inline-block;margin:0;padding:2px 7px;font-size:11px;cursor:pointer;border:1px solid var(--line2);border-radius:8px">Change<input type="file" data-slot="' + esc(x.slot) + '" accept="' + (x.kind === 'model' ? '.glb' : 'image/png,image/webp,image/jpeg') + '" onchange="twSlotSet(this)" style="display:none"></label>' +
        (x.asset ? ' <button class="sec" title="Use the built-in art" data-slot="' + esc(x.slot) + '" onclick="twSlotClear(this)" style="padding:2px 7px;font-size:11px">×</button>' : '') + '</div>';
    }).join('') + '</div><div class="err" id="twSlotErr"></div>';
  twTr(box);
}
function twSlotSend(slot, body, clear){
  var q = '/api/pack-slot?module=' + encodeURIComponent(TW_CFG.module) + '&pack=' + encodeURIComponent($('twPack').value || '') + '&slot=' + encodeURIComponent(slot) + (clear ? '&clear=1' : '');
  api(q, { method: 'POST', body: body }).then(function(r){
    if(!r || r.error){ if($('twSlotErr')){ $('twSlotErr').textContent = (r && r.error) || 'failed'; } return; }
    var sel = $('twPack');
    if(!Array.prototype.some.call(sel.options, function(o){ return o.value === r.pack; })){ var o = document.createElement('option'); o.value = r.pack; o.textContent = r.pack; sel.appendChild(o); }
    sel.value = r.pack;
    twSlotsDraw(r.slots, r.pack); twRender();
  });
}
function twSlotSet(input){ var f = input.files && input.files[0]; if(f){ twSlotSend(input.getAttribute('data-slot'), f, false); } }
function twSlotClear(btn){ twSlotSend(btn.getAttribute('data-slot'), '', true); }
var TW_I18N = {
  en: { cta: 'PLAY FREE', win: 'Victory!', hooks: { match3: 'Swap gems for explosive combos!', block_blast: 'Clear lines for explosive combos!', bottle_sort: 'Sort the colors to clear the tubes!', merge_up: 'Merge matching items to level up!', _def: 'Tap to play and win!' } },
  tr: { cta: 'ÜCRETSİZ OYNA', win: 'Harika Zafer!', hooks: { match3: 'Taşları eşleştir, komboları patlat!', block_blast: 'Satırları temizle, kombo yap!', bottle_sort: 'Renkleri ayır, tüpleri tamamla!', merge_up: 'Eşleştir, en üst seviyeye ulaş!', _def: 'Dokun, oyna ve kazan!' } },
  es: { cta: 'JUEGA GRATIS', win: '¡Victoria!', hooks: { match3: '¡Combina gemas y crea combos!', block_blast: '¡Limpia líneas para combos épicos!', bottle_sort: '¡Ordena los colores en los tubos!', merge_up: '¡Fusiona y sube de nivel!', _def: '¡Toca para jugar y ganar!' } },
  de: { cta: 'GRATIS SPIELEN', win: 'Sieg!', hooks: { match3: 'Kombiniere Juwelen für Combos!', block_blast: 'Räume Reihen für Mega-Combos!', bottle_sort: 'Sortiere alle Farben richtig!', merge_up: 'Verschmelze zum höchsten Level!', _def: 'Tippe, spiele und gewinne!' } }
};
function twOnLang(){
  var lang = $('twLang').value || 'en';
  if(TW_ORIG_TEXTS && lang === TW_ORIG_LANG){
    $('twTitle').value = TW_ORIG_TEXTS.title || '';
    $('twHook').value = TW_ORIG_TEXTS.hook || '';
    $('twWin').value = TW_ORIG_TEXTS.win || '';
    $('twCta').value = TW_ORIG_TEXTS.cta || '';
  } else {
    var d = TW_I18N[lang] || TW_I18N.en;
    var mod = (TW_CFG && TW_CFG.module) || '_def';
    $('twCta').value = d.cta;
    $('twWin').value = d.win;
    $('twHook').value = d.hooks[mod] || d.hooks._def;
  }
  twRender();
}
function twOnPack(){
  if($('twPack').value && $('twChar').value !== 'pack' && !(TW_CFG && TW_OWN_ART[TW_CFG.module])){ $('twChar').value = 'pack'; }
  twRender(); twSlots();
}
function twLoad(vid){
  TW_VID = vid;
  if($('twSaveCur')){ $('twSaveCur').textContent = vid; }
  Promise.all([api('/api/run/' + TW_RUN + '/config/' + encodeURIComponent(vid)), api('/api/packs')]).then(function(res){
    var cfg = res[0], packs = res[1] || [];
    TW_CFG = cfg;
    TW_ORIG_TEXTS = Object.assign({}, cfg.texts || {});
    TW_ORIG_LANG = cfg.language || 'en';
    if($('twPack')){
      $('twPack').innerHTML = '<option value="">None (built-in art)</option>' + packs.map(function(p){ return '<option value="' + esc(p.id) + '">' + esc(p.name) + '</option>'; }).join('');
      $('twPack').value = cfg.asset_pack || '';
    }
    $('twTitle').value = (cfg.texts || {}).title || '';
    $('twHook').value = (cfg.texts || {}).hook || '';
    $('twWin').value = (cfg.texts || {}).win || '';
    $('twCta').value = (cfg.texts || {}).cta || '';
    $('twStyle').value = cfg.style || 'polished';
    if($('twLang')){ $('twLang').value = cfg.language || 'en'; }
    $('twChar').value = cfg.asset_pack && !TW_OWN_ART[cfg.module] ? 'pack' : (cfg.character || 'none');
    $('twSound').value = cfg.sound === false ? '0' : '1';
    $('twMusic').value = typeof cfg.music === 'string' ? cfg.music : 'auto';
    $('twScene').value = cfg.scene || 'castle';
    $('twBg').value = (cfg.theme || {}).bg || '#18162b';
    $('twAcc').value = (cfg.theme || {}).accent || '#c98a1b';
    $('twCtaBg').value = (cfg.theme || {}).cta_bg || '#2ecc71';
    var ph = '';
    cfg.params = Object.assign({}, TW_ADDED[cfg.module], cfg.params);   // settings added after a variant was made still get a slider
    Object.keys(cfg.params).forEach(function(k){
      var v = cfg.params[k];
      if(typeof v === 'number'){
        var b = ((TW_BOUNDS_MOD[cfg.module] || {})[k]) || TW_BOUNDS[k];
        var stp = Number.isInteger(v) ? '1' : '0.05';
        if(b && v >= b[0] && v <= b[1]){
          ph += '<div style="padding:7px 9px;border-radius:10px;background:rgba(255,255,255,.03);border:1px solid var(--line)">' +
            '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px"><label style="margin:0;font-size:11px">' + esc(k) + '</label><strong id="twpv_' + esc(k) + '" style="font-size:12px;color:#f08a5d">' + twValName(cfg.module, k, v) + '</strong></div>' +
            '<input type="range" min="' + b[0] + '" max="' + b[1] + '" step="' + stp + '" data-pk="' + esc(k) + '" value="' + v + '" style="width:100%;accent-color:#f08a5d;cursor:pointer" oninput="$(\'twpv_' + esc(k) + '\').textContent=twValName(TW_CFG.module,\'' + esc(k) + '\',this.value);twParamDeb()">' +
            '<div style="display:flex;justify-content:space-between;font-size:11px;color:var(--mut)"><span>' + b[0] + '</span><span>' + b[1] + '</span></div></div>';
        } else {
          ph += '<div><label>' + esc(k) + '</label><input type="number" step="' + stp + '" data-pk="' + esc(k) + '" value="' + v + '" onchange="twRender()"></div>';
        }
      }
    });
    $('twParams').innerHTML = ph;
    twSlots();
    TW_BASE = twSnap();
    twSyncDecBadge(); twSyncAppr();
    twRender();
  });
}
function twLum(hex){
  var h = String(hex || '#000000').replace('#', '');
  if(h.length === 3){ h = h[0]+h[0]+h[1]+h[1]+h[2]+h[2]; }
  var rgb = [parseInt(h.slice(0,2),16)||0, parseInt(h.slice(2,4),16)||0, parseInt(h.slice(4,6),16)||0].map(function(v){
    v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
}
function twRatio(a, b){ var l1 = twLum(a), l2 = twLum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); }
function twBestText(bg){ return twRatio(bg, '#ffffff') >= twRatio(bg, '#000000') ? '#ffffff' : '#000000'; }
function twShiftHex(hex, towardWhite, amt){
  var h = String(hex || '#000000').replace('#', '');
  if(h.length === 3){ h = h[0]+h[0]+h[1]+h[1]+h[2]+h[2]; }
  var t = towardWhite ? 255 : 0;
  var out = [0, 2, 4].map(function(i){
    var v = parseInt(h.slice(i, i + 2), 16) || 0;
    var nv = Math.max(0, Math.min(255, Math.round(v + (t - v) * amt)));
    return (nv < 16 ? '0' : '') + nv.toString(16);
  }).join('');
  return '#' + out;
}
function twEnsureContrast(bg, col, minR){
  if(twRatio(bg, col) >= minR){ return col; }
  var goLight = twLum(bg) < 0.18;
  for(var step = 1; step <= 18; step++){
    var cand = twShiftHex(col, goLight, step / 18);
    if(twRatio(bg, cand) >= minR){ return cand; }
  }
  for(var step2 = 1; step2 <= 18; step2++){
    var cand2 = twShiftHex(col, !goLight, step2 / 18);
    if(twRatio(bg, cand2) >= minR){ return cand2; }
  }
  return twBestText(bg);
}
function twCollectConfig(){
  var c = JSON.parse(JSON.stringify(TW_CFG));
  c.texts = Object.assign({}, c.texts, { title: $('twTitle').value, hook: $('twHook').value, win: $('twWin').value, cta: $('twCta').value });
  c.style = $('twStyle').value || c.style;
  if($('twLang') && $('twLang').value){ c.language = $('twLang').value; }
  if($('twPack')){ c.asset_pack = $('twPack').value || null; }
  var ch = $('twChar').value;
  c.character = (ch === 'pack' && !c.asset_pack) ? 'fox' : (ch || (TW_OWN_ART[c.module] ? 'none' : 'fox'));
  c.sound = $('twSound').value === '1';
  if($('twMusic') && $('twMusic').value){ c.music = $('twMusic').value; }
  if($('twScene') && $('twScene').value){ c.scene = $('twScene').value; }
  var bg = $('twBg').value, acc = $('twAcc').value, cbg = $('twCtaBg').value;
  var safeCbg = twEnsureContrast(bg, cbg, 3.2);
  var safeAcc = twEnsureContrast(bg, acc, 3.0);
  if(safeCbg !== cbg){ $('twCtaBg').value = safeCbg; }
  if(safeAcc !== acc){ $('twAcc').value = safeAcc; }
  var fg = twBestText(bg), cfgText = twBestText(safeCbg);
  var cb = $('twConBadge');
  if(cb){
    var cr = Math.min(twRatio(bg, fg), twRatio(safeCbg, cfgText)).toFixed(1);
    cb.textContent = 'WCAG AA ' + cr + ':1 ✓';
    cb.style.color = '#4c9a5f';
  }
  c.theme = Object.assign({}, c.theme, { bg: bg, fg: fg, accent: safeAcc, cta_bg: safeCbg, cta_fg: cfgText });
  document.querySelectorAll('#twParams input[data-pk]').forEach(function(inp){
    var k = inp.getAttribute('data-pk'), orig = TW_CFG.params[k];
    c.params[k] = Number.isInteger(orig) ? parseInt(inp.value, 10) : parseFloat(inp.value);
  });
  if(TW_FIT[c.module] && TW_FIT[c.module](c.params)){ Object.keys(c.params).forEach(function(k){ var el = document.querySelector('#twParams input[data-pk="' + k + '"]'), vl = $('twpv_' + k); if(el){ el.value = c.params[k]; } if(vl){ vl.textContent = c.params[k]; } }); }
  return c;
}
function twRender(){
  if(!TW_CFG || !$('twNet')){ return; }
  var c = twCollectConfig();
  var net = $('twNet').value;
  $('twErr').textContent = '';
  api('/api/tweak/render', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: c, network: net === 'all_zip' ? 'raw' : net })
  }).then(function(r){
    if(!r.ok){ $('twErr').textContent = r.error || 'Render error'; return; }
    if(!$('twFrame') || !$('twSize')){ return; }   /* the panel was closed while the preview was rendering */
    TW_HTML = r.html;
    $('twFrame').srcdoc = r.html;
    $('twSize').textContent = r.size_kb + ' KB · ' + (net === 'all_zip' ? 'all 6 networks' : net);
  });
}
var TW_RL_T = null, TW_RL_LAST = null;
function twParamDeb(){
  twDeb();
  clearTimeout(TW_RL_T);
  TW_RL_T = setTimeout(function(){ var m = $('twRlMsg'), b = $('twRlBadge'); if(m){ m.textContent = 'Settings changed. Press Measure to play the level again.'; } if(b){ b.textContent = 'Not evaluated'; b.style.color = 'var(--mut)'; } }, 450);
}
function twRlRun(action, target){
  if(!TW_CFG){ return; }
  var btns = [$('twRlMeasureBtn'), $('twRlEasyBtn'), $('twRlAutoBtn'), $('twRlHardBtn')];
  var msg = $('twRlMsg');
  btns.forEach(function(b){ if(b) b.disabled = true; });
  if(msg) msg.textContent = 'Playing the level…';
  api('/api/tweak/rl-balance', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: twCollectConfig(), action: action, target: target || 'sweet_spot' })
  }).then(function(r){
    btns.forEach(function(b){ if(b) b.disabled = false; });
    if(!r.ok){ if(msg) msg.textContent = 'Error: ' + (r.error || 'failed'); return; }
    TW_RL_LAST = r;
    if(r.recommended_params){
      Object.keys(r.recommended_params).forEach(function(k){
        var inp = document.querySelector('#twParams input[data-pk="' + k + '"]');
        if(inp){
          inp.value = r.recommended_params[k];
          var lb = $('twpv_' + k);
          if(lb) lb.textContent = r.recommended_params[k];
        }
      });
      twRender();
    }
    var v = r.verdict || { band: 'Balanced', color: '#f08a5d', summary: '' };
    var badge = $('twRlBadge');
    if(badge){
      badge.textContent = v.band;
      badge.style.background = v.color + '26';
      badge.style.color = v.color;
      badge.style.border = '1px solid ' + v.color + '66';
    }
    if($('twRlRand')) $('twRlRand').textContent = r.random_win_pct + '%';
    if($('twRlQ')) $('twRlQ').textContent = r.rl_win_pct + '%';
    if($('twRlDur')) $('twRlDur').textContent = r.avg_duration_s + 's';
    if($('twRlGap')) $('twRlGap').textContent = r.moves != null ? r.moves : '—';
    if($('twRlBars')) $('twRlBars').style.display = 'block';
    if($('twRlBarQ')) $('twRlBarQ').style.width = Math.min(100, r.rl_win_pct) + '%';
    if($('twRlBarR')) $('twRlBarR').style.width = Math.min(100, r.random_win_pct) + '%';
    if(msg) msg.textContent = (r.engine ? '[' + r.engine + '] ' : '') + v.summary;
  }).catch(function(e){
    btns.forEach(function(b){ if(b) b.disabled = false; });
    if(msg) msg.textContent = 'Error: ' + e;
  });
}
function twSave(asNew){
  if(!TW_CFG || !TW_RUN || !TW_VID){ return; }
  var b = $('twSaveBtn'), s = $('twSaveMsg');
  if(b) b.disabled = true;
  s.textContent = asNew ? 'Saving as new variant…' : 'Saving…';
  api('/api/tweak/save', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ run_id: TW_RUN, variant: TW_VID, as_new: !!asNew, config: twCollectConfig() })
  }).then(function(r){
    if(b) b.disabled = false;
    if(!r.ok){ s.textContent = 'Error: ' + (r.error || 'save failed'); return; }
    var vid = r.variant || TW_VID;
    TW_BASE = twSnap();
    if(asNew && $('twVar')){
      var opt = document.createElement('option');
      opt.value = vid; opt.textContent = vid;
      $('twVar').appendChild(opt);
      $('twVar').value = vid;
      TW_VID = vid;
      if($('twSaveCur')){ $('twSaveCur').textContent = vid; }
      twSyncDecBadge(); twSyncAppr();
    }
    refresh();
    s.textContent = asNew ? ('✓ Saved as ' + vid + ' (' + r.size_kb + ' KB · ready for A/B Compare!)') : ('✓ Overwrote ' + vid + ' (' + r.size_kb + ' KB)');
    setTimeout(function(){ if(s) s.textContent = ''; }, 4000);
  }).catch(function(e){ if(b) b.disabled = false; s.textContent = 'Error: ' + e; });
}
function twRunQA(){
  if(!TW_CFG){ return; }
  var b = $('twQaBtn'), badge = $('twQaBadge');
  b.disabled = true;
  badge.style.color = '#f08a5d';
  badge.textContent = 'Running 36 headless Chrome strict gates…';
  api('/api/tweak/qa', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: twCollectConfig() })
  }).then(function(r){
    b.disabled = false;
    if(!r.ok){ badge.style.color = '#c4483b'; badge.textContent = '✗ QA Error: ' + (r.error || 'failed'); return; }
    if(r.all_pass && r.strict){
      badge.style.color = '#4c9a5f';
      badge.textContent = '✓ ' + r.passed + '/' + r.total + ' Chrome Strict Gates PASS (' + r.size_kb + ' KB · MRAID · Portrait/Landscape)';
    } else {
      badge.style.color = '#c98a1b';
      var fails = (r.failed || []).map(function(x){ return gateLabel(x.gate); }).join(', ');
      badge.textContent = '! ' + r.passed + '/' + r.total + ' PASS · Failed: ' + fails;
    }
  }).catch(function(e){ b.disabled = false; badge.style.color = '#c4483b'; badge.textContent = '✗ QA Error: ' + e; });
}
var TW_AI_HOOKS = [], TW_VLM_LAST = null;
var AF_LABEL = { shadow: 'Shadow', fragments: 'Loose pieces', framing: 'Framing', low_contrast: 'Low contrast', cut_off: 'Cut off', no_alpha: 'No transparency', empty: 'Empty', size_outlier: 'Size differs from the others', heavy: 'Too many triangles', big_textures: 'Large textures', oversize: 'Oversize', flat: 'Flat' };
function twScanAssets(){
  var out = $('twAssetFix'), pid = $('twPack') && $('twPack').value;
  if(!out){ return; }
  out.style.display = 'block';
  if(!pid){ out.innerHTML = '<div class="hint" style="margin:0">Pick an asset pack above first (built-in art has nothing to repair).</div>'; return; }
  var bg = (twCollectConfig().theme || {}).bg || '';
  var b = $('twAfBtn'); if(b){ b.disabled = true; }
  out.innerHTML = '<div class="hint" style="margin:0;color:#f08a5d">Measuring every 2D sprite in the pack…</div>';
  api('/api/pack/' + encodeURIComponent(pid) + '/fix-scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ bg_hex: bg }) })
    .then(function(r){ return api('/api/pack/' + encodeURIComponent(pid) + '/pending').then(function(p){ TW_AF.pending = (p && p.pending) || []; return r; }).catch(function(){ TW_AF.pending = []; return r; }); })
    .then(function(r){ if(b){ b.disabled = false; } twRenderAssetFix(pid, r); })
    .catch(function(e){ if(b){ b.disabled = false; } out.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ ' + esc(String(e)) + '</div>'; });
}
var TW_AF = { open: false, ids: [], backups: [], regen: [], pending: [] }, TW_REGEN = { running: false };
function afChip(i, good){ return '<span title="' + esc(i.detail) + '" style="font-size:11px;padding:1px 7px;border-radius:999px;border:1px solid ' + (good ? '#22c55e66' : '#f59e0b88') + ';color:' + (good ? '#7fc08e' : '#c98a1b') + '">' + esc(AF_LABEL[i.id] || i.id) + '</span>'; }
function twRenderAssetFix(pid, r, note){
  var out = $('twAssetFix');
  if(r.error){ out.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ ' + esc(r.error) + '</div>'; return; }
  var rows = (r.assets || []).filter(function(a){ return a.issues.length || a.has_backup; });
  var models = (r.models || []).filter(function(m){ return m.issues.length || m.has_backup; });
  var fixIds = rows.filter(function(a){ return a.changed; }).map(function(a){ return a.id; }).concat(models.filter(function(m){ return m.repairable; }).map(function(m){ return m.id; }));
  var backups = rows.filter(function(a){ return a.has_backup; }).map(function(a){ return a.id; }).concat(models.filter(function(m){ return m.has_backup; }).map(function(m){ return m.id; }));
  var regenItems = rows.filter(function(a){ return a.remaining.length; }).map(function(a){ return { id: a.id, label: a.label, role: a.role }; });
  TW_AF.ids = fixIds; TW_AF.backups = backups; TW_AF.regen = regenItems;
  var regen = regenItems.length;
  var badModels = models.filter(function(m){ return m.issues.some(function(i){ return !i.auto; }); }).length;
  var status = fixIds.length ? '<b style="color:#4c9a5f">' + fixIds.length + '</b> can be repaired automatically' : (regen ? '' : '<span style="color:#7fc08e">✓ nothing to repair</span>');
  if(regen){ status += (status ? ' · ' : '') + '<b style="color:#c98a1b">' + regen + '</b> need a new image, generated automatically with FLUX (about 40 s each)'; }
  if(badModels){ status += ' · <b style="color:#c98a1b">' + badModels + '</b> 3D model(s) need a better file (see details)'; }
  var top = '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><div style="font-size:12px;flex:1;min-width:200px"><b>' + r.scanned + '</b> sprites and <b>' + (r.models || []).length + '</b> 3D models measured · ' + status + '</div>' +
    ((fixIds.length || regen) ? '<button class="primary" style="padding:5px 14px;font-size:12px;white-space:nowrap" onclick="twApplyAssetFix(\'' + pid + '\')">Repair automatically</button>' : '') + '</div>';
  var list = rows.map(function(a){
    var chips = a.issues.map(function(i){ return afChip(i, i.fixable); }).join(' ');
    var det = a.issues.map(function(i){ return esc(i.detail); }).join('; ');
    var checker = 'background:repeating-conic-gradient(#8883 0 25%,transparent 0 50%) 0 0/12px 12px;border-radius:6px';
    var after = a.changed ? '<span style="font-size:14px">→</span><img title="after repair" src="' + a.after_preview + '" style="width:48px;height:48px;object-fit:contain;' + checker + '">' : '';
    var regenRow = a.remaining.length ? '<div style="display:flex;gap:6px;align-items:center;margin:2px 0 6px 0;flex-wrap:wrap"><input id="afp_' + a.id + '" value="' + esc(a.label) + '" placeholder="Describe the sprite to generate" style="flex:1;min-width:160px;font-size:11px;padding:3px 7px">' +
      '<button class="sec" style="padding:3px 9px;font-size:11px;white-space:nowrap" onclick="twRegen(\'' + pid + '\',\'' + a.id + '\')" title="Generate a new shadow-free sprite with local FLUX; it replaces this one only if it passes every check, and the original is kept">Regenerate with FLUX</button><span id="afs_' + a.id + '" class="hint" style="margin:0;font-size:11px"></span></div>' : '';
    return '<div style="border-top:1px solid var(--ln);padding:6px 0"><div style="display:flex;gap:8px;align-items:center">' +
      '<img src="/asset/' + encodeURIComponent(pid) + '/' + a.id + '?t=' + Date.now() + '" style="width:48px;height:48px;object-fit:contain;' + checker + '">' + after +
      '<div style="flex:1;min-width:0"><div style="font-size:11px"><b>' + esc(a.role) + '</b> ' + esc(a.label) + (a.fixed_before ? ' <i style="color:var(--mut)">(repaired)</i>' : '') + '</div><div style="margin:2px 0">' + chips + '</div><div class="hint" style="margin:0;font-size:11px">' + det + '</div></div>' +
      (a.has_backup ? '<button class="sec" style="padding:2px 8px;font-size:11px;white-space:nowrap" onclick="twRestoreAsset(\'' + pid + '\',\'' + a.id + '\')">↩ Restore original</button>' : '') + '</div>' + regenRow + '</div>';
  }).join('');
  var mlist = models.map(function(m){
    var st = m.stats || {}, d = st.dims, fd = st.fit_dims;
    var chips = m.issues.map(function(i){ return afChip(i, i.auto || i.fixable); }).join(' ');
    var line = d ? d.join(' × ') + ' (' + (st.tris || 0) + ' triangles)' + (fd && m.repairable ? ' → <b>' + fd.join(' × ') + '</b> after repair' : '') : '';
    return '<div style="border-top:1px solid var(--ln);padding:6px 0;display:flex;gap:8px;align-items:center"><span style="font-size:22px;width:48px;text-align:center"></span>' +
      '<div style="flex:1;min-width:0"><div style="font-size:11px"><b>' + esc(m.role) + '</b> ' + esc(m.label) + (m.fixed_before ? ' <i style="color:var(--mut)">(repaired)</i>' : '') + '</div><div style="margin:2px 0">' + chips + '</div>' +
      '<div class="hint" style="margin:0;font-size:11px">' + line + (m.issues.length ? ' · ' + m.issues.map(function(i){ return esc(i.detail); }).join('; ') : '') + '</div></div>' +
      (m.has_backup ? '<button class="sec" style="padding:2px 8px;font-size:11px;white-space:nowrap" onclick="twRestoreAsset(\'' + pid + '\',\'' + m.id + '\')">↩ Restore original</button>' : '') + '</div>';
  }).join('');
  var total = rows.length + models.length;
  var details = total ? '<details id="afDetails" style="margin-top:8px"' + (TW_AF.open ? ' open' : '') + ' ontoggle="TW_AF.open = this.open"><summary style="cursor:pointer;font-size:12px;font-weight:700">Details (' + total + ')</summary>' +
    (backups.length > 1 ? '<div style="margin:6px 0"><button class="sec" style="padding:2px 9px;font-size:11px" onclick="twRestoreAll(\'' + pid + '\')">↩ Restore all originals (' + backups.length + ')</button></div>' : '') +
    (regen ? '<div style="display:flex;gap:6px;align-items:center;margin:6px 0;font-size:11px;color:var(--mut)">New images use local FLUX (about 40 s per attempt), style <select id="afStyle" style="width:auto;font-size:11px;padding:2px 6px"><option>royal2d</option><option>jelly2d</option><option>2d</option><option>3d</option><option>raw</option></select></div>' : '') +
    list + mlist + '<div class="hint" style="margin:6px 0 0;font-size:11px">Every original is kept and can be restored. Changing a pack makes earlier ads built from it fail the G17 check until they are regenerated. Removing loose pieces can also remove decorative sparkles: check the previews.</div></details>' : '';
  var checker2 = 'background:repeating-conic-gradient(#8883 0 25%,transparent 0 50%) 0 0/12px 12px;border-radius:6px';
  var pend = (TW_AF.pending || []).map(function(p){
    var cands = p.cands.map(function(c){
      return '<div style="text-align:center"><img src="/asset/' + encodeURIComponent(pid) + '/' + p.id + '/pending/' + c.seed + '" style="width:64px;height:64px;object-fit:contain;' + checker2 + '">' +
        '<div style="font-size:11px;color:var(--mut)">' + Math.round(100 * c.score) + '% like the original</div>' +
        '<button class="sec" style="padding:2px 8px;font-size:11px" onclick="twPendingAccept(\'' + pid + '\',\'' + p.id + '\',' + c.seed + ')">Use this</button></div>';
    }).join('');
    return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;padding:6px 0;border-top:1px solid var(--ln)"><div style="text-align:center"><img src="/asset/' + encodeURIComponent(pid) + '/' + p.id + '?t=' + Date.now() + '" style="width:64px;height:64px;object-fit:contain;' + checker2 + '"><div style="font-size:11px;color:var(--mut)">original</div></div><span>→</span>' + cands +
      '<span style="margin-left:auto;display:flex;gap:6px"><button class="sec" style="padding:2px 8px;font-size:11px" onclick="twPendingRetry(\'' + pid + '\',\'' + p.id + '\',\'' + esc(p.label || p.role).replace(/'/g, '') + '\',\'' + esc(p.role) + '\')" title="Generate new candidates with different seeds">↻ Try again</button><button class="sec" style="padding:2px 8px;font-size:11px" onclick="twPendingDiscard(\'' + pid + '\',\'' + p.id + '\')">Keep the original</button></span></div>';
  }).join('');
  var pendBox = pend ? '<div style="margin-top:8px;padding:8px 10px;border-radius:10px;background:rgba(201,138,27,.10);border:1px solid #f59e0b66"><div style="font-size:12px"><b style="color:#c98a1b">Your choice needed</b> · new pictures for sprites that were cut off. They are clean, but a few of them are a different object or a copy of the cut, and no measure tells these apart, so you pick. Nothing was changed yet.</div>' + pend + '</div>' : '';
  out.innerHTML = (note || '') + top + pendBox + details;
}
function twPendingAccept(pid, aid, seed){
  api('/api/pack/' + encodeURIComponent(pid) + '/asset/' + aid + '/accept', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ seed: seed }) }).then(function(){ twScanAssets(); });
}
function twPendingRetry(pid, aid, label, role){
  TW_TRIES[aid] = (TW_TRIES[aid] || 0) + 1;
  twAutoRegen(pid, [{ id: aid, label: label, role: role }], 100 + 100 * TW_TRIES[aid]);
}
function twPendingDiscard(pid, aid){
  api('/api/pack/' + encodeURIComponent(pid) + '/asset/' + aid + '/discard', { method: 'POST' }).then(function(){ twScanAssets(); });
}
function twApplyAssetFix(pid){
  var ids = TW_AF.ids.slice(), regen = TW_AF.regen.slice();
  if(!ids.length && !regen.length){ return; }
  var bg = (twCollectConfig().theme || {}).bg || '';
  var rescan = function(msg){ return api('/api/pack/' + encodeURIComponent(pid) + '/fix-scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ bg_hex: bg }) }).then(function(s){ twRenderAssetFix(pid, s, msg); loadPacks && loadPacks(true); return s; }); };
  if(!ids.length){ twAutoRegen(pid, regen); return; }
  var cfg = null; try { cfg = twCollectConfig(); } catch(e){}
  $('twAssetFix').insertAdjacentHTML('afterbegin', '<div class="hint" style="margin:0 0 6px;color:#f08a5d">Repairing ' + ids.length + ' asset(s)' + (cfg ? ' and checking the real ad before and after (about a minute)' : '') + '…</div>');
  api('/api/pack/' + encodeURIComponent(pid) + '/fix-apply', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ids: ids, bg_hex: bg, verify: !!cfg, config: cfg }) })
    .then(function(r){
      if(r.error){ $('twAssetFix').innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ ' + esc(r.error) + '</div>'; return; }
      var v = r.verify, undone = v && v.reverted;
      var msg = undone ?
        '<div style="padding:6px 9px;border-radius:10px;background:rgba(201,138,27,.12);border:1px solid #f59e0b66;font-size:11px;color:#c98a1b;margin-bottom:8px"><b>↩ Repair undone.</b> In the real ad it made ' + v.new.map(esc).join(', ') + ' fail, so the pack is exactly as it was. Try the regenerate option in Details instead.</div>' :
        '<div style="padding:6px 9px;border-radius:10px;background:rgba(76,154,95,.12);border:1px solid #22c55e55;font-size:11px;color:#7fc08e;margin-bottom:8px"><b>✓ Repaired ' + r.fixed.length + ' asset(s).</b> ' +
        (v ? 'Checked in the real ad: no gate got worse. ' : '') + (r.failed.length ? r.failed.length + ' skipped. ' : '') + 'Originals are kept under Details. <button class="sec" style="padding:2px 8px;font-size:11px;margin-left:6px" onclick="twRender()">Re-render preview</button></div>';
      return rescan(msg).then(function(s){ if(s && TW_AF.regen.length){ twAutoRegen(pid, TW_AF.regen.slice()); } });
    });
}
// The progress bar lives outside #twAssetFix so the panel can re-render while jobs run.
function afProgress(text, frac, tone){
  var bar = $('afProgress');
  if(!bar){ bar = document.createElement('div'); bar.id = 'afProgress'; $('twAssetFix').insertAdjacentElement('afterend', bar); }
  var col = tone === 'bad' ? '#c98a1b' : (tone === 'ok' ? '#4c9a5f' : '#f08a5d');
  bar.style.cssText = 'margin-top:8px';
  bar.innerHTML = '<div style="display:flex;justify-content:space-between;gap:8px;font-size:11px;margin-bottom:3px"><span>' + text + '</span><span style="color:var(--mut)">' + Math.round(100 * frac) + '%</span></div>' +
    '<div style="height:8px;border-radius:999px;background:rgba(127,127,127,.25);overflow:hidden"><div style="height:100%;width:' + Math.round(100 * frac) + '%;background:' + col + ';border-radius:999px;transition:width .4s"></div></div>';
}
var TW_TRIES = {};
function twAutoRegen(pid, items, seedBase){
  if(TW_REGEN.running || !items.length){ return; }
  TW_REGEN.running = true;
  var total = items.length, done = 0, ok = 0, bad = [];
  var bg = (twCollectConfig().theme || {}).bg || '', ts = ($('twStyle') || {}).value || '';
  var style = ($('afStyle') || {}).value || (ts === 'jelly' ? 'jelly2d' : 'royal2d');
  function finish(){
    TW_REGEN.running = false;
    api('/api/pack/' + encodeURIComponent(pid) + '/pending').then(function(p){ var n = ((p && p.pending) || []).length; if(n){ afProgress(n + ' new image(s) wait for your choice below (cut-off sprites always wait for your choice)' + (bad.length ? ' · no image passed the checks for: ' + esc(bad.join(', ')) : ''), 1, 'bad'); } }).catch(function(){});
    afProgress('Generated ' + ok + ' of ' + total + ' new image(s)' + (bad.length ? ' · no image passed the checks for: ' + esc(bad.join(', ')) + ' (the originals are untouched)' : ''), 1, bad.length ? 'bad' : 'ok');
    twScanAssets();
  }
  function next(){
    var it = items.shift();
    if(!it){ finish(); return; }
    var name = esc(it.label || it.role);
    afProgress('Generating ' + (done + 1) + ' of ' + total + ': ' + name + '…', done / total);
    api('/api/pack/' + encodeURIComponent(pid) + '/asset/' + it.id + '/regenerate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ subject: it.label || it.role, style: style, bg_hex: bg, seeds: 3, seed_base: seedBase || 100 }) }).then(function(r){
      if(r.error){ bad.push(it.label || it.role); done++; return next(); }
      var off = 0, tries = 0;
      (function poll(){
        api('/api/job/' + r.id + '?offset=' + off).then(function(j){
          if(!j || (j.error && !j.status)){ setTimeout(poll, 2000); return; }
          off = j.offset || off;
          tries += (String(j.log || '').match(/ seed \d+ /g) || []).length;
          if(j.status === 'done'){ ok++; done++; return next(); }
          if(j.status === 'failed' || j.status === 'cancelled'){ bad.push(it.label || it.role); done++; return next(); }
          afProgress('Generating ' + (done + 1) + ' of ' + total + ': ' + name + (j.status === 'running' ? ' (attempt ' + Math.min(3, tries + 1) + ' of 3)' : ' (waiting for the GPU queue)') + '…', (done + Math.min(0.9, (tries + (j.status === 'running' ? 0.4 : 0)) / 3)) / total);
          setTimeout(poll, 1500);
        }).catch(function(){ setTimeout(poll, 2500); });
      })();
    }).catch(function(){ bad.push(it.label || it.role); done++; next(); });
  }
  next();
}
function twRestoreAll(pid){
  var ids = TW_AF.backups.slice();
  (function next(){
    var id = ids.shift();
    if(!id){ twScanAssets(); return; }
    api('/api/pack/' + encodeURIComponent(pid) + '/asset/' + id + '/restore', { method: 'POST' }).then(next);
  })();
}
function twRegen(pid, aid){
  var subj = ($('afp_' + aid).value || '').trim(), st = $('afs_' + aid);
  if(!subj){ st.textContent = 'Describe the sprite first'; return; }
  var bg = (twCollectConfig().theme || {}).bg || '', style = ($('afStyle') || {}).value || 'royal2d';
  st.style.color = ''; st.textContent = 'queued…';
  api('/api/pack/' + encodeURIComponent(pid) + '/asset/' + aid + '/regenerate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ subject: subj, style: style, bg_hex: bg, seeds: 3 }) }).then(function(r){
    if(r.error){ st.style.color = '#c4483b'; st.textContent = r.error; return; }
    var off = 0;
    (function poll(){
      api('/api/job/' + r.id + '?offset=' + off).then(function(j){
        if(!j || (j.error && !j.status)){ return; }
        off = j.offset || off;
        if(j.status === 'done'){ st.style.color = '#7fc08e'; st.textContent = '✓ replaced'; twScanAssets(); }
        else if(j.status === 'failed' || j.status === 'cancelled'){ st.style.color = '#c98a1b'; st.textContent = 'no new image passed the checks, the original is untouched' + (j.error ? ' (' + j.error + ')' : ''); }
        else { st.textContent = j.status === 'running' ? 'generating… up to 3 attempts' : 'queued…'; setTimeout(poll, 1500); }
      });
    })();
  });
}
function twRestoreAsset(pid, aid){
  api('/api/pack/' + encodeURIComponent(pid) + '/asset/' + aid + '/restore', { method: 'POST' }).then(function(r){
    if(r.error){ alert(r.error); return; }
    twScanAssets();
  });
}
function twRunVlmQA(){
  if(!TW_CFG){ return; }
  var b = $('twVlmBtn'), out = $('twAiOut');
  b.disabled = true;
  out.style.display = 'block';
  out.innerHTML = '<div class="hint" style="margin:0;color:#f08a5d">Capturing 9:16 + 16:9 screenshots and running local Vision LLM audit… (~6–12s)</div>';
  api('/api/tweak/vlm-qa', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: twCollectConfig() })
  }).then(function(r){
    b.disabled = false;
    if(!r.ok){ out.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ VLM QA Error: ' + esc(r.error || 'failed') + '</div>'; return; }
    TW_VLM_LAST = r;
    var vc = r.verdict === 'PASS' ? '#4c9a5f' : (r.verdict === 'WARN' ? '#c98a1b' : '#c4483b');
    var checks = (r.checks || []).map(function(c){
      var ic = c.status === 'pass' ? '✓' : (c.status === 'warn' ? '!' : '✗');
      return '<div style="font-size:11px;padding:4px 7px;border-radius:6px;background:rgba(29,27,23,.22);border:1px solid var(--line)"><b>' + ic + ' ' + esc(c.name) + ':</b> <span style="color:var(--mut)">' + esc(c.detail) + '</span></div>';
    }).join('');
    var sugs = (r.suggestions || []).length ? '<div style="margin-top:6px;font-size:11px;color:var(--mut)"><b>Suggestions:</b> ' + r.suggestions.map(function(s){ return esc(s); }).join(' · ') + '</div>' : '';
    var fixBtn = (r.verdict !== 'PASS' || r.score < 92) ? '<button class="primary" id="twFixBtn" style="margin-left:auto;padding:3px 11px;font-size:11px" onclick="twApplyVlmFix()">Auto-Fix with AI</button>' : '';
    out.innerHTML = '<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">' +
      '<span style="font-size:12px;font-weight:800;padding:2px 9px;border-radius:999px;background:' + vc + '26;color:' + vc + ';border:1px solid ' + vc + '66">' + esc(r.verdict) + ' · ' + r.score + '/100</span>' +
      '<span style="font-size:11px;font-weight:700;color:' + (r.portrait_ok ? '#4c9a5f' : '#c4483b') + '">9:16 ' + (r.portrait_ok ? '✓' : '✗') + '</span>' +
      '<span style="font-size:11px;font-weight:700;color:' + (r.landscape_ok ? '#4c9a5f' : '#c4483b') + '">16:9 ' + (r.landscape_ok ? '✓' : '✗') + '</span>' +
      '<span class="hint" style="margin:0;font-size:11px">' + esc(r.model) + ' · ' + r.elapsed_sec + 's</span>' +
      fixBtn +
    '</div>' +
    (r.summary ? '<div style="font-size:12px;margin-bottom:6px">' + esc(r.summary) + '</div>' : '') +
    '<div style="display:grid;grid-template-columns:1fr 1fr;gap:5px">' + checks + '</div>' + sugs +
    '<div id="twVlmAssets" style="margin-top:7px"></div>' +
    '<div id="twFixOut" style="margin-top:7px;display:none"></div>';
    twVlmAssetHint();
  }).catch(function(e){ b.disabled = false; out.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ VLM QA Error: ' + esc(String(e)) + '</div>'; });
}
function twVlmAssetHint(){
  // The VLM misses most sprite defects (experiment 012), so the measured asset scan runs next to it and links to the repair panel.
  var box = $('twVlmAssets'), pid = $('twPack') && $('twPack').value;
  if(!box){ return; }
  if(!pid){ box.innerHTML = ''; return; }
  box.innerHTML = '<div class="hint" style="margin:0;color:#f08a5d">Measuring the asset pack…</div>';
  var bg = (twCollectConfig().theme || {}).bg || '';
  api('/api/pack/' + encodeURIComponent(pid) + '/fix-scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ bg_hex: bg }) }).then(function(r){
    if(r.error){ box.innerHTML = ''; return; }
    var fit = (r.models || []).filter(function(m){ return m.repairable || m.issues.some(function(i){ return !i.auto; }); }).length;
    var parts = [];
    if(r.fixable){ parts.push('<b style="color:#4c9a5f">' + r.fixable + '</b> sprite(s) can be repaired automatically'); }
    if(r.needs_regeneration){ parts.push('<b style="color:#c98a1b">' + r.needs_regeneration + '</b> need regeneration'); }
    if(fit){ parts.push('<b style="color:#c98a1b">' + fit + '</b> 3D model(s) with a size problem'); }
    if(!parts.length){ box.innerHTML = '<div class="hint" style="margin:0;color:#7fc08e">Asset scan (measured): no sprite or 3D model needs repair.</div>'; return; }
    box.innerHTML = '<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:6px 9px;border-radius:10px;background:rgba(201,138,27,.10);border:1px solid #f59e0b55;font-size:11px"><span><b>Asset scan (measured):</b> ' + parts.join(' · ') + '</span>' +
      '<button class="sec" style="margin-left:auto;padding:3px 10px;font-size:11px" onclick="twOpenAssetFix()">Open Fix Assets</button></div>';
  }).catch(function(){ box.innerHTML = ''; });
}
function twOpenAssetFix(){ twScanAssets(); var a = $('twAssetFix'); if(a){ a.scrollIntoView({block: 'nearest'}); } }
function twApplyVlmFix(){
  if(!TW_CFG || !TW_VLM_LAST){ return; }
  var b = $('twFixBtn'), fo = $('twFixOut');
  if(b){ b.disabled = true; b.textContent = 'Fixing…'; }
  if(fo){ fo.style.display = 'block'; fo.innerHTML = '<div class="hint" style="margin:0;color:#f08a5d">Applying AI-recommended fixes to copy, style &amp; onboarding parameters…</div>'; }
  api('/api/tweak/vlm-fix', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: twCollectConfig(), audit: TW_VLM_LAST })
  }).then(function(r){
    if(b){ b.disabled = false; b.textContent = 'Auto-Fix with AI'; }
    if(!r.ok || !r.patch){ if(fo) fo.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ Auto-Fix Error: ' + esc(r.error || 'failed') + '</div>'; return; }
    var p = r.patch;
    if(p.texts){
      if($('twHook') && p.texts.hook) $('twHook').value = p.texts.hook;
      if($('twCta') && p.texts.cta) $('twCta').value = p.texts.cta;
      if($('twWin') && p.texts.win) $('twWin').value = p.texts.win;
    }
    if(p.style && $('twStyle')) $('twStyle').value = p.style;
    if(p.params){
      Object.keys(p.params).forEach(function(k){
        var el = document.querySelector('#twParams input[data-pk="' + k + '"]'), vl = $('twpv_' + k);
        if(el){ el.value = p.params[k]; }
        if(vl){ vl.textContent = p.params[k]; }
      });
    }
    twRender();
    if(fo){
      fo.innerHTML = '<div style="padding:7px 9px;border-radius:10px;background:rgba(76,154,95,.12);border:1px solid #22c55e55;display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">' +
        '<div style="font-size:11px;color:#7fc08e"><b>✓ Applied AI Fixes (' + r.elapsed_sec + 's):</b> ' + (r.changes || []).map(esc).join(' · ') + '</div>' +
        '<button class="sec" style="padding:3px 9px;font-size:11px;border-color:#22c55e66;color:#7fc08e" onclick="twRunVlmQA()">Re-Check VLM QA</button>' +
      '</div>';
    }
  }).catch(function(e){ if(b){ b.disabled = false; b.textContent = 'Auto-Fix with AI'; } if(fo) fo.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ Auto-Fix Error: ' + esc(String(e)) + '</div>'; });
}
function twGenAiHooks(){
  if(!TW_CFG){ return; }
  var b = $('twHookBtn'), out = $('twAiOut'), lang = ($('twLang') && $('twLang').value) || 'en';
  b.disabled = true;
  out.style.display = 'block';
  out.innerHTML = '<div class="hint" style="margin:0;color:#f08a5d">Generating 4 native UA hook &amp; CTA angles (' + esc(lang.toUpperCase()) + ') with local Ollama…</div>';
  api('/api/tweak/ai-hooks', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: twCollectConfig(), language: lang })
  }).then(function(r){
    b.disabled = false;
    if(!r.ok || !(r.variants || []).length){ out.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ AI Hook Error: ' + esc(r.error || 'no variants') + '</div>'; return; }
    TW_AI_HOOKS = r.variants;
    var cards = TW_AI_HOOKS.map(function(v, i){
      return '<div style="padding:7px 9px;border-radius:10px;background:rgba(29,27,23,.24);border:1px solid var(--line);display:flex;flex-direction:column;gap:4px">' +
        '<div style="display:flex;align-items:center;justify-content:space-between;gap:6px"><span style="font-size:11px;font-weight:800;color:#f08a5d;text-transform:uppercase">' + esc(v.angle) + '</span>' +
          '<div style="display:flex;gap:4px">' +
            '<button class="sec" style="padding:2px 7px;font-size:11px" onclick="twApplyAiHook(' + i + ')">Preview</button>' +
            '<button class="sec" style="padding:2px 7px;font-size:11px;color:#4c9a5f;border-color:#22c55e55" onclick="twSaveAiHook(' + i + ')">Save A/B</button>' +
          '</div></div>' +
        '<div style="font-size:12px;font-weight:700">"' + esc(v.hook) + '"</div>' +
        '<div style="font-size:11px;color:var(--mut)">CTA: <b>' + esc(v.cta) + '</b> · Win: ' + esc(v.win_text) + '</div>' +
      '</div>';
    }).join('');
    out.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px"><span style="font-size:11px;font-weight:700;color:#f08a5d">4 UA Copy Variants (' + esc((r.language || lang).toUpperCase()) + ')</span><span class="hint" style="margin:0;font-size:11px">' + esc(r.model) + ' · ' + r.elapsed_sec + 's</span></div>' +
      '<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">' + cards + '</div>';
  }).catch(function(e){ b.disabled = false; out.innerHTML = '<div class="hint" style="margin:0;color:#c4483b">✗ AI Hook Error: ' + esc(String(e)) + '</div>'; });
}
function twApplyAiHook(i){
  var v = TW_AI_HOOKS[i]; if(!v){ return; }
  if($('twHook')) $('twHook').value = v.hook;
  if($('twCta')) $('twCta').value = v.cta;
  if($('twWin')) $('twWin').value = v.win_text;
  twRender();
}
function twSaveAiHook(i){
  twApplyAiHook(i);
  twSave(true);
}
function twExportZip(){
  if(!TW_CFG){ return; }
  var b = $('twZipBtn'), s = $('twSaveMsg');
  b.disabled = true; s.textContent = 'Packaging 6 Ad Networks + RL report (.zip)…';
  fetch('/api/tweak/export-zip', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: twCollectConfig(), rl_report: TW_RL_LAST || {} })
  }).then(function(resp){
    if(!resp.ok){ return resp.json().then(function(j){ throw new Error(j.error || 'ZIP export failed'); }); }
    return resp.blob();
  }).then(function(blob){
    b.disabled = false;
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = (TW_RUN || TW_CFG.module) + '_' + (TW_VID || 'v00') + '_all_6_networks.zip';
    a.click();
    setTimeout(function(){ URL.revokeObjectURL(a.href); }, 1500);
    s.textContent = '✓ Downloaded 6-Network Campaign Pack (.zip)';
    setTimeout(function(){ if(s) s.textContent = ''; }, 3500);
  }).catch(function(e){ b.disabled = false; s.textContent = 'Error: ' + e.message; });
}
function twExportN8n(){
  if(!TW_CFG){ return; }
  var b = $('twN8nBtn'), s = $('twSaveMsg');
  b.disabled = true; s.textContent = 'Generating n8n workflow JSON…';
  api('/api/tweak/n8n-workflow', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ config: twCollectConfig(), run_id: TW_RUN, variant: TW_VID, base_url: location.origin })
  }).then(function(r){
    b.disabled = false;
    if(!r.ok){ s.textContent = 'Error: ' + (r.error || 'failed'); return; }
    var blob = new Blob([JSON.stringify(r.workflow, null, 2)], { type: 'application/json;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'n8n_' + (TW_CFG.module || 'playable') + '_pipeline.json';
    a.click();
    setTimeout(function(){ URL.revokeObjectURL(a.href); }, 1500);
    s.textContent = '✓ Downloaded n8n Workflow JSON (ready for Import from File)';
    setTimeout(function(){ if(s) s.textContent = ''; }, 3500);
  }).catch(function(e){ b.disabled = false; s.textContent = 'Error: ' + e; });
}
function twDownload(){
  var net = $('twNet').value;
  if(net === 'all_zip'){ twExportZip(); return; }
  if(!TW_HTML){ return; }
  var blob = new Blob([TW_HTML], { type: 'text/html;charset=utf-8' });
  var a = document.createElement('a'); a.href = URL.createObjectURL(blob);
  a.download = (TW_RUN + '_' + TW_VID + '_tweaked_' + net + '.html'); a.click();
  setTimeout(function(){ URL.revokeObjectURL(a.href); }, 1000);
}
function cancelJob(id){ if(confirm(t('confirm_cancel'))){ api('/api/job/' + id + '/cancel', { method: 'POST' }).then(refresh); } }
function reuse(id){ api('/api/run/' + id + '/brief').then(function(b){ if(b.game_name){ setBrief(b); tab('gen'); $('okmsg').textContent = t('briefloaded'); } else { alert(t('nobrief')); } }); }
function modal(h){ $('mcontent').innerHTML = h; $('modal').classList.add('on'); }
function closeModal(){ $('modal').classList.remove('on'); $('mcontent').innerHTML = ''; CMP.active = ''; }
var DEVS = { pp: [390, 844], pl: [844, 390], tp: [768, 1024], tl: [1024, 768] }, DEV = 'pp';
try { DEV = localStorage.getItem('pas_dev') || 'pp'; if(!DEVS[DEV]){ DEV = 'pp'; } } catch(e){}
function applyDev(){
  var d = DEVS[DEV], w = d[0], h = d[1], mw = Math.min(innerWidth - 90, DEV === 'pp' ? 300 : 720), mh = Math.min(innerHeight - 260, 650), s = Math.min(mw / w, mh / h), ph = $('pwrap'), f = $('pv');
  if(!ph){ return; } ph.style.width = Math.round(w * s) + 'px'; ph.style.height = Math.round(h * s) + 'px';
  if(f){ f.style.width = w + 'px'; f.style.height = h + 'px'; f.style.transform = 'scale(' + s + ')'; }
  document.querySelectorAll('.devs button').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-d') === DEV); });
}
function setDev(k){ DEV = k; try { localStorage.setItem('pas_dev', k); } catch(e){} applyDev(); }
function preview(id){
  api('/api/run/' + id).then(function(r){
    var vs = r.variants || [], noV = !vs.length, first = noV ? null : vs[0].id;
    if(noV && !r.has_index){ modal('<h2>' + esc((r.brief || {}).game_name) + '</h2><p class="s">' + t('nogame') + '</p>'); return; }
    var devs = ['pp', 'pl', 'tp', 'tl'].map(function(k){ return '<button class="sec sm" data-d="' + k + '" onclick="setDev(\'' + k + '\')">' + t('dev_' + k) + '</button>'; }).join('');
    modal('<h2>' + esc((r.brief || {}).game_name) + ' <span style="font-size:13px;color:var(--mut)">' + esc(r.id) + '</span></h2>' + (noV ? '<div class="err" style="margin:6px 0">' + esc(t('nogates', (r.gates_failed || []).map(function(g){ var l = gateLabel(g); return l === g ? g : g + ' (' + l + ')'; }).join(', ') || r.status)) + '</div>' : '') +
      '<div class="vtabs">' + vs.map(function(v){ return '<button class="sec" onclick="showVar(\'' + id + '\',\'' + v.id + '\')">' + v.id + (v.ok ? '' : (v.ok === null ? ' ?' : ' ✗')) + '</button>'; }).join('') + '</div><div class="devs">' + devs + '</div>' +
      '<div class="phone" id="pwrap"><iframe id="pv" sandbox="allow-scripts"></iframe></div><p class="s" id="vinfo" style="text-align:center;margin-top:10px"></p>');
    window.CURV = vs; applyDev(); if(!noV){ showVar(id, first); } else { setFrame($('pv'), '/run/' + id + '/index.html'); }
  });
}
window.addEventListener('resize', applyDev);
/* Playable preview: we take the text and write it to srcdoc (iframe sandbox="allow-scripts", no same-origin). The server's CSP header only protects direct access; sandboxed iframes loaded via src would be empty with this header. */
function setFrame(f, url){ if(!f){ return; } fetch(url, { cache: 'no-store' }).then(function(r){ return r.ok ? r.text() : Promise.reject(r.status); }).then(function(t){ f.srcdoc = t; }).catch(function(){ f.srcdoc = '<body style="margin:0;background:#000;color:#fff;font:14px sans-serif;display:grid;place-items:center;height:100vh">preview unavailable</body>'; }); }
function showVar(id, vid){ var f = $('pv'); if(!f){ return; } setFrame(f, '/run/' + id + '/variants/' + vid + '.html?t=' + Date.now()); var v = (window.CURV || []).filter(function(x){ return x.id === vid; })[0] || {};
  $('vinfo').textContent = (v.axes && v.axes.length ? t('axis') + v.axes.join(', ') : t('mainvar')) + ' · ' + ((v.texts || {}).hook || ''); }
function md(tx){
  var lines = tx.split('\n'), out = '', inUl = false, tbl = [];
  function inl(s){ return esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>').replace(/_(.+?)_/g, '<i>$1</i>'); }
  function flushT(){ if(!tbl.length){ return; } var rows = tbl.filter(function(r){ return !/^\|\s*-/.test(r); }).map(function(r){ return r.replace(/^\||\|$/g, '').split('|').map(function(c){ return c.trim(); }); });
    out += '<table>' + rows.map(function(r, i){ return '<tr>' + r.map(function(c){ return '<' + (i ? 'td' : 'th') + '>' + inl(c) + '</' + (i ? 'td' : 'th') + '>'; }).join('') + '</tr>'; }).join('') + '</table>'; tbl = []; }
  lines.forEach(function(l){
    if(/^\|/.test(l)){ tbl.push(l); return; } flushT();
    if(/^\s*[-*] /.test(l)){ if(!inUl){ out += '<ul>'; inUl = true; } out += '<li>' + inl(l.replace(/^\s*[-*] /, '')) + '</li>'; return; } if(inUl){ out += '</ul>'; inUl = false; }
    var m = /^(#{1,3}) (.*)/.exec(l); if(m){ out += '<h' + m[1].length + '>' + inl(m[2]) + '</h' + m[1].length + '>'; } else if(l.trim()){ out += '<p>' + inl(l) + '</p>'; }
  }); flushT(); if(inUl){ out += '</ul>'; } return out;
}
function report(id){ fetch('/run/' + id + '/report.md').then(function(r){ return r.ok ? r.text() : t('norep'); }).then(function(tx){ modal('<div class="report" style="width:min(860px,88vw)">' + md(tx) + '</div>'); }); }
/* ---------------- assets ---------------- */
function loadPacks(quiet){
  if(!quiet && !$('packs').innerHTML){ $('packs').innerHTML = '<div class="skel" style="height:56px"></div><div class="skel" style="height:56px"></div>'; }
  return api('/api/packs').then(function(ps){
    if(ps && ps.error){ PACKS = []; if(!quiet){ $('packs').innerHTML = '<div class="err">' + esc(ps.error) + '</div>'; } return; }
    PACKS = ps; var cur = $('asset_pack') ? $('asset_pack').value : '';
    if($('asset_pack')){ $('asset_pack').innerHTML = '<option value="">' + t('none_pack') + '</option>' + ps.map(function(p){ return '<option value="' + p.id + '">' + esc(p.name) + ' · ' + esc(p.owner) + ' (' + p.images + ' ' + t('imgs') + ', ' + p.audio + ' ' + t('snds') + ')</option>'; }).join(''); $('asset_pack').value = cur; onPack(); }
    $('packs').innerHTML = ps.length ? ps.map(function(p){ return '<div class="pk ' + (CUR_PACK === p.id ? 'on' : '') + '" data-pk="' + p.id + '" tabindex="0" role="button" onkeydown="kbClick(event)" onclick="openPack(\'' + p.id + '\')"><span class="pkth">' + (p.cover ? '<img loading="lazy" src="/asset/' + p.id + '/' + p.cover + '" alt="">' : '') + '</span><span class="pkt"><b>' + esc(p.name) + '</b><small>' + esc(p.owner) + ' · ' + p.images + ' ' + t('imgs') + ' · ' + p.audio + ' ' + t('snds') + ' · ' + Math.round(p.bytes / 1000) + ' KB</small></span></div>'; }).join('') : '<div class="hint">' + t('no_pack') + '</div>';
    if(CUR_PACK && ps.some(function(p){ return p.id === CUR_PACK; })){ openPack(CUR_PACK, true); }
    badgePacks(ps.map(function(p){ return p.id; }));
  }).catch(function(){ if(!quiet){ $('packs').innerHTML = errorState('loadPacks()'); } });
}
var BADGE_RUN = 0;
function badgePacks(ids){
  var run = ++BADGE_RUN;
  (function next(i){
    if(run !== BADGE_RUN || i >= ids.length){ return; }
    api('/api/pack/' + ids[i] + '/fix-scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }).then(function(r){
      var n = r && !r.error ? (r.fixable || 0) + (r.models_fixable || 0) + (r.needs_regeneration || 0) : 0;
      var el = document.querySelector('.pk[data-pk="' + ids[i] + '"] small');
      if(n && el && !el.querySelector('.fixbadge')){ el.insertAdjacentHTML('beforeend', ' · <span class="fixbadge" style="color:#c98a1b;font-weight:700" title="' + esc(t('fixbadge_tip')) + '">' + t('fixbadge', n) + '</span>'); }
    }).catch(function(){}).then(function(){ next(i + 1); });
  })(0);
}
function createPack(){
  $('np_err').textContent = '';
  api('/api/packs', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: $('np_name').value, owner: $('np_owner').value, note: $('np_note').value, rights_confirmed: $('np_rights').checked }) }).then(function(r){
    if(r.error){ $('np_err').textContent = r.error; return; }
    $('np_name').value = $('np_owner').value = $('np_note').value = ''; $('np_rights').checked = false; $('newpack').open = false; CUR_PACK = r.id; loadPacks();
  });
}
function roleOpts(kind, sel){ var rs = ROLES; var list = kind === 'audio' ? rs.audio_events : (kind === 'model3d' ? (rs.model3d_roles || ['character_3d', 'machine_3d', 'cash_3d', 'prop_3d']) : rs.image_roles.map(function(r){ return r.id; })); return list.map(function(r){ return '<option value="' + r + '"' + (r === sel ? ' selected' : '') + '>' + r + '</option>'; }).join(''); }
function openPack(id, keep){
  CUR_PACK = id;
  Promise.all([ROLES ? Promise.resolve(ROLES) : api('/api/asset-roles').then(function(r){ ROLES = r; return r; }), api('/api/pack/' + id)]).then(function(res){
    var p = res[1]; if(p.error){ $('packView').innerHTML = '<div class="err">' + esc(p.error) + '</div>'; return; }
    var used = p.assets.reduce(function(a, x){ return a + x.bytes; }, 0), lim = ROLES.limits.pack_bytes;
    var roleHelp = ROLES.image_roles.map(function(r){ var k = 'rh_' + r.id; return '<b>' + r.id + '</b>: ' + esc(I[k] ? t(k) : r.help); }).join(' · ');
    $('packView').innerHTML = '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><h2 style="margin:0">' + esc(p.name) + '</h2><span class="chip">' + esc(p.owner) + '</span><span class="chip ok">' + t('rights_ok') + '</span><button class="sec sm danger" style="margin-left:auto" onclick="delPack(\'' + id + '\')">' + t('delpack') + '</button></div>' +
      '<div class="hint">' + t('budget', Math.round(used / 1000), Math.round(lim / 1000)) + '</div><div class="mbud"><i class="' + (used > lim * .8 ? 'hi' : '') + '" style="width:' + Math.min(100, 100 * used / lim) + '%"></i></div>' +
      '<h3 class="as-h">' + t('as_add') + '</h3><div class="drop" id="drop" onclick="$(\'fileIn\').click()">' + t('dropt', Math.round(ROLES.limits.audio_bytes / 1000)) + '</div><input type="file" id="fileIn" multiple style="display:none" accept="image/*,audio/*,.glb">' +
      '<details id="agBox" style="margin-top:10px;border:1px solid var(--ln);border-radius:10px;padding:10px 12px;background:var(--bg2)"><summary style="cursor:pointer;font-weight:600">' + t('ag_title') + ' <span id="agStat" class="chip" style="margin-left:8px">…</span></summary>' +
      '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px"><label style="font-size:12px">' + t('ag_style') + '<select id="agStyle"><option value="royal2d">royal2d (2D painterly)</option><option value="jelly2d">jelly2d (2D soft)</option><option value="2d">2d (legacy)</option><option value="3d">3d (legacy)</option></select></label>' +
      '<label style="font-size:12px">' + t('ag_bg') + '<input id="agBg" placeholder="#2c1d4d"></label></div>' +
      '<div class="hint" style="margin:8px 0 4px">' + t('ag_lines') + '</div>' +
      '<textarea id="agSpec" rows="4" style="width:100%;font-family:monospace;font-size:12px" placeholder="tile:0 = ruby heart gem\ntile:1 = emerald leaf crystal\ncharacter:idle = friendly fox hero\nbackground = sunlit fantasy meadow"></textarea>' +
      '<div style="display:flex;gap:8px;align-items:center;margin-top:8px"><button class="sm" onclick="runArtgen(\'' + id + '\')">' + t('ag_btn') + '</button><button class="sec sm" onclick="fillAgSample()">' + t('ag_preset') + '</button><span id="agMsg" class="hint" style="margin:0"></span></div>' +
      '<pre id="agLog" style="display:none;max-height:140px;overflow:auto;font-size:11px;margin-top:8px;padding:8px;background:var(--bg);border-radius:6px"></pre></details>' +
      '<div id="staged"></div><h3 class="as-h">' + t('as_list', p.assets.length) + '</h3><details class="rolehelp"><summary>' + t('roles') + '</summary><div>' + roleHelp + '</div></details><div class="agrid" id="agrid">' + (p.assets.length ? p.assets.map(function(a){ return assetCard(id, a); }).join('') : emptyState('image', t('es_assets_t'), t('es_assets_h'))) + '</div>';
    api('/api/artgen/status').then(function(st){ var el = $('agStat'); if(!el){ return; } el.textContent = st.ready ? t('ag_ready') : t('ag_missing'); el.classList.toggle('ok', !!st.ready); el.title = st.info || ''; });
    document.querySelectorAll('#agrid iframe[data-glb]').forEach(function(f){ setFrame(f, f.getAttribute('data-glb')); });
    var d = $('drop'); ['dragover', 'dragenter'].forEach(function(e){ d.addEventListener(e, function(ev){ ev.preventDefault(); d.classList.add('over'); }); }); ['dragleave', 'drop'].forEach(function(e){ d.addEventListener(e, function(ev){ ev.preventDefault(); d.classList.remove('over'); }); });
    d.addEventListener('drop', function(ev){ stage(ev.dataTransfer.files); }); $('fileIn').onchange = function(){ stage(this.files); this.value = ''; };
    document.querySelectorAll('.pk').forEach(function(x){ x.classList.toggle('on', x.getAttribute('onclick').indexOf(id) >= 0); });
  });
}
function assetCard(pid, a){
  var media = a.kind === 'image' ? '<img src="/asset/' + pid + '/' + a.id + '" alt="">' : (a.kind === 'model3d' ? '<iframe sandbox="allow-scripts" data-glb="/glb-preview/' + pid + '/' + a.id + '" style="width:100%;height:100%;border:0;display:block;background:transparent"></iframe>' : '<audio controls src="/asset/' + pid + '/' + a.id + '"></audio>');
  var chips = (a.role === 'character' ? ROLES.moods : []).map(function(m){ return '<span onclick="addTag(\'' + pid + '\',\'' + a.id + '\',\'' + m + '\')">+ ' + m + '</span>'; }).join('');
  return '<div class="asset"' + (a.role === 'none' ? ' style="opacity:.52;border-style:dashed"' : '') + '><div class="thumb">' + media + (a.role !== 'none' ? '<span class="arole">' + esc(a.role) + '</span>' : '') + '</div><select onchange="saveAsset(\'' + pid + '\',\'' + a.id + '\',this.parentNode)">' + roleOpts(a.kind, a.role) + '</select>' +
    '<input placeholder="' + t('tags_ph') + '" value="' + esc(a.tags.join(', ')) + '" onchange="saveAsset(\'' + pid + '\',\'' + a.id + '\',this.parentNode)"><input placeholder="' + t('name_ph') + '" value="' + esc(a.label) + '" onchange="saveAsset(\'' + pid + '\',\'' + a.id + '\',this.parentNode)">' +
    (chips ? '<div class="tagchips">' + chips + '</div>' : '') + '<div style="display:flex;justify-content:space-between;align-items:center;margin-top:6px"><small style="color:var(--mut)">' + (a.w ? a.w + '×' + a.h + ' · ' : '') + Math.round(a.bytes / 1000) + ' KB</small><button class="sec sm danger" onclick="delAsset(\'' + pid + '\',\'' + a.id + '\')">' + t('del') + '</button></div></div>';
}
function saveAsset(pid, aid, box){
  var f = box.querySelectorAll('select,input'), tags = f[1].value.split(',').map(function(x){ return x.trim().toLowerCase(); }).filter(Boolean);
  api('/api/pack/' + pid + '/asset/' + aid, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: f[0].value, tags: tags, label: f[2].value }) }).then(function(r){ if(r.error){ alert(r.error); } openPack(pid, true); loadPacks(true); });
}
function addTag(pid, aid, tag){ api('/api/pack/' + pid).then(function(p){ var a = p.assets.filter(function(x){ return x.id === aid; })[0]; var tags = a.tags.slice(); if(tags.indexOf(tag) < 0){ tags.push(tag); } api('/api/pack/' + pid + '/asset/' + aid, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tags: tags }) }).then(function(){ openPack(pid, true); }); }); }
function delAsset(pid, aid){ if(confirm(t('confirm_asset'))){ api('/api/pack/' + pid + '/asset/' + aid + '/delete', { method: 'POST' }).then(function(){ openPack(pid, true); loadPacks(true); }); } }
function delPack(id){ if(confirm(t('confirm_pack'))){ api('/api/pack/' + id + '/delete', { method: 'POST' }).then(function(){ CUR_PACK = null; $('packView').innerHTML = '<div class="empty">' + t('packdel') + '</div>'; loadPacks(); }); } }
function fillAgSample(){ $('agSpec').value = 'tile:0 = ruby heart gem\ntile:1 = emerald leaf crystal\ntile:2 = sapphire star gem\ntile:3 = amber sun coin'; }
function runArtgen(pid){
  var subjects = {};
  ($('agSpec').value || '').split('\n').forEach(function(ln){
    var m = ln.match(/^\s*([a-z0-9:_-]+)\s*=\s*(.+?)\s*$/i);
    if(m){ subjects[m[1].toLowerCase()] = m[2]; }
  });
  if(!Object.keys(subjects).length){ $('agMsg').textContent = t('ag_lines'); return; }
  $('agMsg').textContent = t('ag_queued'); $('agLog').style.display = 'block'; $('agLog').textContent = '';
  api('/api/pack/' + pid + '/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ subjects: subjects, style: $('agStyle').value, bg_hex: ($('agBg').value || '').trim() || null })
  }).then(function(r){
    if(r.error){ $('agMsg').textContent = r.error; return; }
    var jid = r.id, off = 0;
    function poll(){
      api('/api/job/' + jid + '?offset=' + off).then(function(j){
        if(!j || j.error && !j.status){ return; }
        if(j.log){ $('agLog').textContent += j.log; off = j.offset || off; }
        if(j.status === 'done'){ $('agMsg').textContent = t('ag_done'); openPack(pid, true); loadPacks(true); }
        else if(j.status === 'failed' || j.status === 'cancelled'){ $('agMsg').textContent = j.status + ': ' + (j.error || ''); }
        else { setTimeout(poll, 1200); }
      });
    }
    poll();
  });
}
var AI_Q = [];
var AI_PRESETS = {
  royal_tiles: [
    ['tile:0', 'bright ruby red faceted heart gem with golden trim'],
    ['tile:1', 'bright emerald green faceted diamond gem with soft highlights'],
    ['tile:2', 'bright sky-blue cyan star crystal gem'],
    ['tile:3', 'bright golden royal crown jewel with ruby accents'],
    ['background', 'hand-painted 2D sunlit fantasy castle meadow with warm golden light, clean open center']
  ],
  boosters: [
    ['booster:row', 'bright crimson and gold double-ended horizontal rocket firework pointing left and right'],
    ['booster:col', 'bright royal blue and gold double-ended vertical rocket firework pointing up and down'],
    ['booster:bomb', 'bright red wooden royal TNT bomb barrel with golden bands and sparkling lit fuse'],
    ['booster:color', 'bright radiant rainbow crystal magic disco orb with golden royal rings']
  ],
  mascot: [
    ['character:idle', 'cute friendly orange fox hero smiling warmly, portrait bust, vibrant highlights'],
    ['character:happy', 'cute friendly orange fox hero cheering joyfully with big grin and sparkles, portrait bust'],
    ['character:sad', 'cute friendly orange fox hero looking worried with sad puppy eyes, portrait bust']
  ],
  dungeon: [
    ['character:idle', 'cute brave blue-armored chibi knight hero smiling with golden shield, portrait bust'],
    ['item:0', 'gleaming golden treasure chest overflowing with bright gold coins'],
    ['hazard:0', 'bright blazing orange-red fiery lava fireball with fierce eyes'],
    ['obstacle:0', 'bright emerald green goblin king boss warrior wearing shiny golden crown'],
    ['background', 'hand-painted 2D dark stone castle dungeon courtyard with warm glowing torches, clean center']
  ],
  bakery: [
    ['tile:0', 'bright golden wheat sheaf tied with red ribbon'],
    ['tile:1', 'warm crispy golden butter croissant pastry'],
    ['tile:2', 'bright pink strawberry frosted cupcake with cherry on top'],
    ['tile:3', 'bright glazed chocolate donut with colorful sprinkles'],
    ['tile:4', 'bright tiered festive birthday cake with glowing candle'],
    ['tile:5', 'bright golden master chef crown trophy cake with ruby gem']
  ]
};
function initAiTab(){
  api('/api/artgen/status').then(function(st){
    var el = $('aiStat'); if(!el){ return; }
    el.textContent = st.ready ? t('ag_ready') : t('ag_missing');
    el.classList.toggle('ok', !!st.ready);
    el.title = st.info || '';
  });
  aiRefreshPacks();
  aiRenderQueue();
  aiOnRole();
}
function aiRefreshPacks(selectId){
  api('/api/packs').then(function(ps){
    PACKS = ps;
    var sel = $('aiPack'), cur = selectId || sel.value;
    sel.innerHTML = ps.length ? ps.map(function(p){ var n = (p.counts && p.counts.total != null) ? p.counts.total : ((p.images || 0) + (p.audio || 0)); return '<option value="' + esc(p.id) + '">' + esc(p.name) + (n ? ' (' + n + ')' : '') + '</option>'; }).join('') : '<option value="">—</option>';
    if(cur && ps.some(function(p){ return p.id === cur; })){ sel.value = cur; }
    aiLoadGallery();
  });
}
function aiLoadGallery(){
  var pid = $('aiPack').value, host = $('aiGal');
  if(!pid){ host.innerHTML = emptyState('layers', t('es_aipack_t'), t('es_aipack_h')); return; }
  api('/api/pack/' + pid).then(function(p){
    var imgs = (p.assets || []).filter(function(a){ return a.kind === 'image'; });
    $('aiGalSub').textContent = p.name + ' · ' + imgs.length + ' assets';
    host.innerHTML = imgs.length ? imgs.map(function(a){
      var tag = a.tags && a.tags.length ? (':' + a.tags[0]) : '';
      return '<div class="ai-tile"><img src="/asset/' + pid + '/' + a.id + '" alt=""><small><b>' + esc(a.role + tag) + '</b> ' + esc(a.label || '') + '</small></div>';
    }).join('') : emptyState('image', t('es_assets_t'), t('es_assets_h'));
  });
}
function aiQuickPack(){
  var name = ($('aiNewName').value || '').trim();
  if(!name){ $('aiMsg').textContent = t('ai_no_pack'); return; }
  api('/api/packs', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name: name, owner: 'Local AI', rights_confirmed: true, note: 'Generated with local FLUX.2' })
  }).then(function(r){
    if(r.error){ $('aiMsg').textContent = r.error; return; }
    $('aiNewName').value = ''; $('aiMsg').textContent = '✓ ' + r.name;
    loadPacks(true); aiRefreshPacks(r.id);
  });
}
function aiOnRole(){
  var r = $('aiRole').value, ph = 'auto (0, 1, 2)';
  if(r === 'character'){ ph = 'idle / happy / sad / wow'; }
  else if(r === 'booster'){ ph = 'row / col / bomb / color'; }
  else if(r === 'background'){ ph = '(none needed)'; }
  $('aiTag').placeholder = ph;
}
function aiNextKey(role, tag){
  var clean = (tag || '').trim().toLowerCase().replace(/[^a-z0-9_-]/g, '');
  if(role === 'background'){ return 'background'; }
  if(clean){ return role + ':' + clean; }
  var used = {}; AI_Q.forEach(function(x){ used[x.key] = 1; });
  for(var i = 0; i < 30; i++){ var k = role + ':' + i; if(!used[k]){ return k; } }
  return role + ':' + Date.now();
}
function aiEnhancePrompt(){
  var inp = $('aiPrompt'), btn = $('aiEnhBtn'), msg = $('aiEnhMsg');
  var raw = (inp && inp.value || '').trim();
  if(!raw){ if(inp) inp.focus(); return; }
  if(btn){ btn.disabled = true; btn.textContent = 'Enhancing…'; }
  if(msg){ msg.textContent = 'Local AI is expanding your idea into a production FLUX.2 prompt…'; }
  api('/api/ai/enhance-prompt', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt: raw, role: $('aiRole').value, style: $('aiStyle') ? $('aiStyle').value : 'royal2d' })
  }).then(function(r){
    if(btn){ btn.disabled = false; btn.textContent = 'Enhance'; }
    if(!r.ok){ if(msg) msg.textContent = 'Error: ' + (r.error || 'failed'); return; }
    inp.value = r.enhanced;
    if(msg){ msg.style.color = '#4c9a5f'; msg.textContent = '✓ Enhanced with ' + (r.engine || 'Local AI') + ' — ready to Add to Queue!'; }
  }).catch(function(e){
    if(btn){ btn.disabled = false; btn.textContent = 'Enhance'; }
    if(msg){ msg.textContent = 'Error: ' + e; }
  });
}
function aiAddItem(){
  var prompt = ($('aiPrompt').value || '').trim();
  if(!prompt){ $('aiPrompt').focus(); return; }
  var key = aiNextKey($('aiRole').value, $('aiTag').value);
  AI_Q = AI_Q.filter(function(x){ return x.key !== key; });
  AI_Q.push({ key: key, prompt: prompt });
  $('aiPrompt').value = ''; $('aiTag').value = '';
  aiRenderQueue();
}
function aiPreset(name){
  var list = AI_PRESETS[name] || [];
  list.forEach(function(pair){
    AI_Q = AI_Q.filter(function(x){ return x.key !== pair[0]; });
    AI_Q.push({ key: pair[0], prompt: pair[1] });
  });
  aiRenderQueue();
}
function aiRemove(i){ AI_Q.splice(i, 1); aiRenderQueue(); }
function aiClear(){ AI_Q = []; aiRenderQueue(); }
function aiRenderQueue(){
  $('aiCount').textContent = AI_Q.length;
  var host = $('aiQueue'), go = $('aiGo');
  if(go){
    go.disabled = !AI_Q.length;
    go.style.opacity = AI_Q.length ? '1' : '.48';
    go.textContent = AI_Q.length ? ('Generate ' + AI_Q.length + ' Assets (~' + Math.max(1, Math.round(AI_Q.length * 0.5)) + ' min)') : t('ai_gen_btn');
  }
  if(!AI_Q.length){ host.innerHTML = emptyState('spark', t('es_q_t'), t('es_q_h')); return; }
  host.innerHTML = AI_Q.map(function(x, i){
    return '<div class="ai-row"><b>' + esc(x.key) + '</b><span title="' + esc(x.prompt) + '">' + esc(x.prompt) + '</span><button class="sec sm danger" onclick="aiRemove(' + i + ')">×</button></div>';
  }).join('');
}
function aiParseProgress(fullLog, totalItems){
  var doneItems = (fullLog.match(/Image saved successfully/g) || []).length;
  var stepMatches = fullLog.match(/(\d+)\/(\d+)\s*\[[^\]]*<([^,\]]+)/g);
  var curFrac = 0, eta = '', stepTxt = '';
  if(stepMatches && stepMatches.length){
    var last = stepMatches[stepMatches.length - 1];
    var m = /(\d+)\/(\d+)\s*\[[^\]]*<([^,\]]+)/.exec(last);
    if(m){
      var s = parseInt(m[1], 10), tot = Math.max(1, parseInt(m[2], 10));
      curFrac = Math.min(1, s / tot);
      stepTxt = 'Step ' + s + '/' + tot;
      eta = (m[3] || '').trim();
    }
  }
  var pct = Math.min(99, Math.max(5, Math.round(((doneItems + (doneItems < totalItems ? curFrac : 0)) / Math.max(1, totalItems)) * 100)));
  return { pct: pct, done: doneItems, stepTxt: stepTxt, eta: eta };
}
function aiGenerate(){
  var pid = $('aiPack').value;
  if(!pid){ $('aiMsg').textContent = t('ai_no_pack'); return; }
  if(!AI_Q.length){ $('aiMsg').textContent = t('ai_empty_q'); return; }
  var subjects = {}, totalItems = AI_Q.length;
  AI_Q.forEach(function(x){ subjects[x.key] = x.prompt; });
  $('aiGo').disabled = true; $('aiMsg').textContent = '';
  $('aiProgWrap').style.display = 'block';
  $('aiProgBar').style.width = '5%';
  $('aiProgBar').style.background = 'var(--acc)';
  $('aiProgPct').textContent = '5%';
  $('aiProgLbl').textContent = 'Loading local FLUX.2 model (0/' + totalItems + ')…';
  $('aiProgMeta').textContent = 'Local Apple Silicon MLX';
  $('aiLog').textContent = '';
  api('/api/pack/' + pid + '/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ subjects: subjects, style: $('aiStyle').value, bg_hex: ($('aiBg').value || '').trim() || null })
  }).then(function(r){
    if(r.error){ $('aiGo').disabled = false; $('aiMsg').textContent = r.error; $('aiProgWrap').style.display = 'none'; return; }
    var jid = r.id, off = 0;
    function poll(){
      api('/api/job/' + jid + '?offset=' + off).then(function(j){
        if(!j || j.error && !j.status){ $('aiGo').disabled = false; return; }
        if(j.log){
          $('aiLog').textContent += j.log;
          $('aiLog').scrollTop = $('aiLog').scrollHeight;
          off = j.offset || off;
          var pr = aiParseProgress($('aiLog').textContent, totalItems);
          $('aiProgBar').style.width = pr.pct + '%';
          $('aiProgPct').textContent = pr.pct + '%';
          $('aiProgLbl').textContent = 'Generating asset ' + Math.min(totalItems, pr.done + 1) + '/' + totalItems + (pr.stepTxt ? ' · ' + pr.stepTxt : '');
          $('aiProgMeta').textContent = pr.eta ? ('ETA ' + pr.eta + ' · Local MLX') : 'Local Apple Silicon MLX';
        }
        if(j.status === 'done'){
          $('aiGo').disabled = false;
          $('aiProgBar').style.width = '100%';
          $('aiProgPct').textContent = '100%';
          $('aiProgLbl').textContent = '✓ Generated & imported ' + totalItems + '/' + totalItems + ' assets!';
          $('aiProgMeta').textContent = 'Saved to Asset Pack';
          aiRefreshPacks(pid); loadPacks(true);
        } else if(j.status === 'failed' || j.status === 'cancelled'){
          $('aiGo').disabled = false;
          $('aiProgBar').style.background = '#c4483b';
          $('aiProgLbl').textContent = '✗ ' + j.status + ': ' + (j.error || '');
        } else { setTimeout(poll, 1000); }
      });
    }
    poll();
  });
}
function aiUseInCreate(){
  var pid = $('aiPack').value;
  if(!pid){ return; }
  tab('gen');
  setTimeout(function(){ if($('asset_pack')){ $('asset_pack').value = pid; onPack(); } }, 120);
}
/* ---- SQL Analytics Dashboard ---- */
var ANA_SQLS = [
  "SELECT r.module, COUNT(DISTINCT r.run_id) AS runs, COUNT(v.variant_id) AS variants, ROUND(100.0 * SUM(v.ok) / MAX(1, COUNT(v.variant_id)), 1) AS pass_pct, ROUND(AVG(r.sec), 1) AS avg_sec FROM runs r LEFT JOIN variants v ON v.run_id = r.run_id GROUP BY r.module ORDER BY variants DESC",
  "WITH latest AS (SELECT run_id, variant_id, decision, warned, ts, ROW_NUMBER() OVER (PARTITION BY run_id, variant_id ORDER BY id DESC) AS rn FROM decisions) SELECT run_id, variant_id, decision, warned, ts FROM latest WHERE rn = 1 ORDER BY ts DESC LIMIT 25",
  "SELECT run_id, variant_id, size_kb, ok, hook_match, axes FROM variants ORDER BY size_kb DESC LIMIT 20",
  "SELECT n.name AS network, c.module, SUM(f.impressions) AS imps, ROUND(1000.0 * SUM(f.installs) / MAX(1, SUM(f.impressions)), 2) AS ipm, ROUND(100.0 * SUM(f.d7_revenue_usd) / MAX(0.01, SUM(f.spend_usd)), 1) AS d7_roas_pct FROM fact_ad_events f JOIN dim_creatives c ON c.creative_id = f.creative_id JOIN dim_networks n ON n.network_id = f.network_id GROUP BY n.name, c.module ORDER BY ipm DESC LIMIT 20"
];
function setSql(i){ $('anaSql').value = ANA_SQLS[i] || ANA_SQLS[0]; runSql(); }
function anaSub(id){
  ['overview','ua','rl','sql'].forEach(function(k){
    var p = $('ap-' + k); if(p){ p.style.display = (k === id) ? '' : 'none'; }
  });
  document.querySelectorAll('#anaTabs button').forEach(function(b){ b.classList.toggle('on', b.getAttribute('data-at') === id); });
}
/* A rate as a thin bar plus the number, for the Insights tables. */
function pbar(v, kind){ return v == null ? '—' : '<span class="pb"><i class="' + kind + '" style="width:' + Math.max(3, Math.min(100, v)) + '%"></i></span>' + v + '%'; }
function loadAnalytics(){
  onSimGame();
  loadUa();
  api('/api/analytics').then(function(d){
    var k = d.kpi || {}, a = d.agreement || {};
    var verdict = [];
    if((k.total_decisions || 0) < 30){ verdict.push(t('ana_few', k.total_decisions || 0)); }
    if(a.recall != null && a.recall < 50){ verdict.push(t('ana_recall', a.recall)); }
    if(k.gate_pass_rate != null && k.accept_rate != null && k.gate_pass_rate - k.accept_rate > 40){ verdict.push(t('ana_gap', k.gate_pass_rate, k.accept_rate)); }
    $('anaKpis').innerHTML = (verdict.length ? '<div style="grid-column:1/-1;padding:10px 14px;border-left:4px solid #c98a1b;background:var(--card2,rgba(201,138,27,.08));border-radius:10px;font-size:13px;line-height:1.5"><b>' + t('ana_read') + '</b> ' + verdict.join(' ') + '</div>' : '') +
      '<div class="kpi"><small>' + L('Total Runs', 'Toplam üretim') + '</small><b>' + (k.total_runs || 0) + '</b></div>' +
      '<div class="kpi"><small>' + L('Total Variants', 'Toplam varyant') + '</small><b>' + (k.total_variants || 0) + '</b></div>' +
      '<div class="kpi"><small>' + L('Gate Pass Rate', 'Kapı geçme oranı') + '</small><b>' + (k.gate_pass_rate != null ? k.gate_pass_rate + '%' : '—') + '</b></div>' +
      '<div class="kpi"><small>' + L('Avg Build Time', 'Ort. üretim süresi') + '</small><b>' + (k.avg_run_sec != null ? k.avg_run_sec + ' s' : '—') + '</b></div>' +
      '<div class="kpi"><small>' + L('Human Decisions', 'İnsan kararı') + '</small><b>' + (k.total_decisions || 0) + '</b></div>' +
      '<div class="kpi"><small>' + L('Human Accept Rate', 'İnsan kabul oranı') + '</small><b>' + (k.accept_rate != null ? k.accept_rate + '%' : '—') + '</b></div>';
    var mChips = ['precision','recall','f1','accuracy'].map(function(x){ return '<span class="chip acc">' + x.toUpperCase() + ': ' + (a[x] != null ? a[x] + '%' : '—') + '</span>'; }).join(' ');
    $('anaJudge').innerHTML = '<div style="display:flex;gap:6px;flex-wrap:wrap">' + mChips + '</div>' +
      '<div class="cm-grid">' +
      '<div class="cm-cell"><small>' + L('True Positive (Warned &amp; Not Accepted)', 'Doğru pozitif (uyarıldı, kabul edilmedi)') + '</small><b>' + (a.tp || 0) + '</b></div>' +
      '<div class="cm-cell"><small>' + L('False Positive (Warned &amp; Accepted)', 'Yanlış pozitif (uyarıldı, kabul edildi)') + '</small><b>' + (a.fp || 0) + '</b></div>' +
      '<div class="cm-cell"><small>' + L('False Negative (No Warn &amp; Not Accepted)', 'Yanlış negatif (uyarı yok, kabul edilmedi)') + '</small><b>' + (a.fn || 0) + '</b></div>' +
      '<div class="cm-cell"><small>' + L('True Negative (No Warn &amp; Accepted)', 'Doğru negatif (uyarı yok, kabul edildi)') + '</small><b>' + (a.tn || 0) + '</b></div></div>';
    $('anaMod').innerHTML = (d.by_module && d.by_module.length) ? ('<table class="atbl"><tr><th>' + L('Module', 'Modül') + '</th><th>' + L('Runs', 'Üretim') + '</th><th>' + L('Variants', 'Varyant') + '</th><th>' + L('Pass %', 'Geçme %') + '</th><th>' + L('Avg s', 'Ort. sn') + '</th><th>' + L('Accept', 'Kabul') + '</th></tr>' +
      d.by_module.map(function(r){ return '<tr><td><b>' + esc(r.module) + '</b></td><td>' + r.runs + '</td><td>' + r.variants + '</td><td>' + pbar(r.pass_rate, 'ok') + '</td><td>' + (r.avg_sec != null ? r.avg_sec : '—') + '</td><td>' + (r.decided ? (r.accepted + '/' + r.decided) : '—') + '</td></tr>'; }).join('') + '</table>') : '<div class="empty">' + L('No runs yet.', 'Henüz üretim yok.') + '</div>';
    $('anaAxis').innerHTML = (d.by_axis && d.by_axis.length) ? ('<table class="atbl"><tr><th>' + L('Axis', 'Eksen') + '</th><th>' + L('Variants', 'Varyant') + '</th><th>' + L('Gate pass %', 'Kapı geçme %') + '</th><th>' + L('Human accept %', 'İnsan kabul %') + '</th></tr>' +
      d.by_axis.map(function(r){ return '<tr><td><b>' + esc(r.axis) + '</b></td><td>' + r.variants + '</td><td>' + pbar(r.pass_rate, 'ok') + '</td><td>' + pbar(r.accept_rate, 'acc') + '</td></tr>'; }).join('') + '</table>') : '<div class="empty">' + L('No variant axes yet.', 'Henüz varyant ekseni yok.') + '</div>';
    $('anaGates').innerHTML = (d.top_gates && d.top_gates.length) ? ('<table class="atbl"><tr><th>' + L('Gate', 'Kapı') + '</th><th>' + L('Failures', 'Hata') + '</th></tr>' +
      d.top_gates.map(function(g){ return '<tr><td><code>' + esc(gateLabel(g.gate)) + '</code></td><td><b>' + g.failures + '</b></td></tr>'; }).join('') + '</table>') : '<div class="empty">' + L('No gate failures recorded.', 'Kayıtlı kapı hatası yok.') + '</div>';
    runSql();
  });
  loadMetrics();
}
function loadMetrics(){
  api('/api/metrics').then(function(m){
    var r = m.runs, a = m.accept, g = m.golden, tm = m.timing, ft = r.first_try_valid;
    var row = function(k, v){ return '<tr><td>' + k + '</td><td><b>' + v + '</b></td></tr>'; };
    var gold = Object.keys(g.questions || {}).map(function(q){ var v = g.questions[q];
      return '<tr><td><code>' + esc(q) + '</code></td><td>' + v.pct + '% <small>(' + L('baseline', 'taban') + ' ' + v.majority_baseline_pct + '%, kappa ' + v.kappa + ')</small></td></tr>'; }).join('');
    $('anaMetrics').innerHTML = '<table class="atbl">' +
      row(L('Brief run, median time', 'Brief üretimi, medyan süre'), (r.brief_run_median_sec != null ? r.brief_run_median_sec + ' s' : '—')) +
      row(L('Template run, per variant', 'Şablon üretimi, varyant başına'), (r.template_sec_per_variant_median != null ? r.template_sec_per_variant_median + ' s' : '—')) +
      row(L('Tokens (local model, money cost 0)', 'Token (yerel model, para maliyeti 0)'), r.tokens_total) +
      row(L('Config valid on first try', 'İlk denemede geçerli config'), ft.n ? (ft.k + '/' + ft.n + ' = ' + ft.pct + '%') : '—') +
      row(L('Runs not ok / errors recorded', 'Başarısız üretim / kayıtlı hata'), r.failed_runs + ' / ' + r.errors_recorded) +
      row(L('Human accept rate', 'İnsan kabul oranı'), a.n ? (a.accepted + '/' + a.n + ' = ' + a.pct + '% (95% ' + a.ci95[0] + '–' + a.ci95[1] + ')') : '—') +
      '</table>' +
      '<h3 style="margin:14px 0 4px">' + L('Golden set: AI judge vs human labels', 'Altın set: yapay zekâ yargıcı ve insan etiketi') + (g.items ? ' (n=' + g.items + ')' : '') + '</h3>' +
      (gold ? '<table class="atbl">' + gold + '</table>' : '<div class="empty">—</div>') +
      '<h3 style="margin:14px 0 4px">' + L('Manual vs tool time', 'Elle ve araçla süre') + '</h3>' +
      (tm.measured ? '<table class="atbl">' + tm.rows.map(function(x){ return '<tr><td>' + esc(x.task) + '</td><td>' + x.manual_sec + ' s → ' + x.tool_sec + ' s (×' + x.speedup + ')</td></tr>'; }).join('') + '</table><div class="s">' + esc(tm.caveat) + '</div>'
        : '<div class="empty">' + esc(tm.why) + '</div>');
  });
}
function runSql(){
  $('anaSqlErr').textContent = '';
  api('/api/analytics/sql', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sql: $('anaSql').value })
  }).then(function(r){
    if(r.error){ $('anaSqlErr').textContent = r.error; $('anaSqlOut').innerHTML = ''; return; }
    if(!r.columns || !r.columns.length){ $('anaSqlOut').innerHTML = '<div class="empty">No rows.</div>'; return; }
    $('anaSqlOut').innerHTML = '<table class="atbl"><tr>' + r.columns.map(function(c){ return '<th>' + esc(c) + '</th>'; }).join('') + '</tr>' +
      r.rows.map(function(row){ return '<tr>' + row.map(function(v){ return '<td>' + esc(v == null ? '' : v) + '</td>'; }).join('') + '</tr>'; }).join('') + '</table>';
  });
}
function loadUa(){
  api('/api/analytics/ua').then(function(u){
    var isCsv = u.source === 'csv_upload';
    var badge = $('uaSrcBadge');
    if(badge){
      badge.className = 'chip ' + (isCsv ? 'ok' : 'warn');
      badge.textContent = isCsv ? '● LIVE CSV FEED (Uploaded MMP/BigQuery)' : 'Simulated UA Feed · MMP/BigQuery Schema';
    }
    if($('uaResetBtn')){ $('uaResetBtn').style.display = isCsv ? '' : 'none'; }
    $('uaMeta').textContent = 'Source: ' + (isCsv ? 'Uploaded CSV' : 'Simulated') + ' · Portfolio Baseline IPM: ' + (u.baseline_ipm || 0) + ' · Promoted UA Winners in RAG: ' + (u.promoted_to_rag || 0);
    $('uaNet').innerHTML = (u.by_network && u.by_network.length) ? ('<table class="atbl"><tr><th>Network</th><th>Imps</th><th>CTR</th><th>IPM</th><th>CPI</th><th>D7 ROAS</th></tr>' +
      u.by_network.map(function(n){
        return '<tr><td><b>' + esc(n.name) + '</b></td><td>' + n.impressions + '</td><td>' + n.ctr_pct + '%</td><td><b>' + n.ipm + '</b></td><td>$' + n.cpi_usd + '</td><td>' + n.d7_roas_pct + '%</td></tr>';
      }).join('') + '</table>') : '<div class="empty">No UA telemetry yet.</div>';
    $('uaTop').innerHTML = (u.top_creatives && u.top_creatives.length) ? ('<table class="atbl"><tr><th>Creative</th><th>Module</th><th>IPM</th><th>D7 ROAS</th><th>Bayesian P(beat)</th></tr>' +
      u.top_creatives.slice(0, 6).map(function(c){
        var pb = c.p_beat_baseline_pct, cls = pb == null ? 'warn' : (pb >= 80 ? 'ok' : (pb >= 50 ? 'acc' : 'warn'));
        var pbTxt = pb == null ? 'n/a · small sample' : (pb >= 99.9 ? '&gt;99.9%' : pb + '%');
        return '<tr><td><b>' + esc(c.game_name) + '</b> <small style="color:var(--mut)">' + esc(c.variant_id) + '</small></td><td>' + esc(c.module) + '</td><td><b>' + c.ipm + '</b></td><td>' + c.d7_roas_pct + '%</td><td><span class="chip ' + cls + '" title="Monte Carlo, 1200 draws; shown as &gt;99.9% when every draw won. n/a below 1000 impressions or 20 installs.">' + pbTxt + '</span></td></tr>';
      }).join('') + '</table>') : '<div class="empty">No creatives yet.</div>';
  });
}
function promoteUa(){
  var b = $('uaPromBtn'); b.disabled = true;
  api('/api/analytics/ua/promote', { method: 'POST' }).then(function(r){
    b.disabled = false;
    if(r.error){ $('uaMeta').textContent = 'Error: ' + r.error; return; }
    $('uaMeta').textContent = r.promoted ? ('✓ Promoted ' + r.promoted + ' Bayesian UA winners (P(beat baseline) ≥ 65%) into Hybrid RRF RAG Creative Memory.') : ('Nothing promoted. ' + (r.note || ''));
    loadUa(); runRag();
  }).catch(function(e){ b.disabled = false; $('uaMeta').textContent = String(e); });
}
function uploadUaCsv(inp){
  var f = inp.files && inp.files[0]; if(!f){ return; }
  f.text().then(function(txt){
    return fetch('/api/analytics/ua/upload', { method: 'POST', headers: { 'Content-Type': 'text/csv' }, body: txt }).then(function(r){ return r.json(); });
  }).then(function(r){
    inp.value = '';
    if(r.error){ $('uaMeta').textContent = 'CSV Error: ' + r.error; return; }
    $('uaMeta').textContent = '✓ Ingested ' + r.rows_ingested + ' live UA event rows from CSV into Star Schema!';
    loadUa(); runSql();
  }).catch(function(e){ inp.value = ''; $('uaMeta').textContent = String(e); });
}
function resetUaCsv(){
  api('/api/analytics/ua/reset', { method: 'POST' }).then(function(){ loadUa(); runSql(); });
}
function onSimGame(){
  var g = $('simGame') ? $('simGame').value : 'match3';
  var epsHtml = '<div><label>Episodes / Policy</label><select id="simEps"><option value="60">60</option><option value="120" selected>120</option><option value="250">250</option></select></div>';
  if(g === 'match3'){
    $('simFields').innerHTML = '<div class="row3"><div><label>Grid Size</label><select id="simSize"><option value="5">5×5</option><option value="6">6×6</option></select></div><div><label>Moves</label><input id="simMoves" type="number" min="5" max="20" value="10"></div><div><label>Goal Score</label><input id="simGoal" type="number" min="90" max="600" value="300"></div></div>' +
      '<div class="row3"><div><label>Ice Blockers</label><input id="simIce" type="number" min="0" max="12" value="4"></div><div><label>2-HP Crates</label><input id="simCrates" type="number" min="0" max="8" value="2"></div>' + epsHtml + '</div>';
  } else if(g === 'block_blast'){
    $('simFields').innerHTML = '<div class="row3"><div><label>Grid Size</label><select id="simSize"><option value="6">6×6</option><option value="7" selected>7×7</option><option value="8">8×8</option></select></div><div><label>Goal Lines</label><input id="simGoal" type="number" min="2" max="6" value="4"></div><div><label>Prefill Ratio</label><input id="simPrefill" type="number" step="0.05" min="0.05" max="0.4" value="0.28"></div></div>' +
      '<div class="row2"><div><label>Extra Piece Slack</label><input id="simSlack" type="number" min="1" max="8" value="3"></div>' + epsHtml + '</div>';
  } else if(g === 'bottle_sort'){
    $('simFields').innerHTML = '<div class="row3"><div><label>Colors</label><input id="simColors" type="number" min="2" max="6" value="4"></div><div><label>Tube Capacity</label><input id="simCap" type="number" min="3" max="5" value="4"></div><div><label>Empty Tubes</label><input id="simEmpty" type="number" min="1" max="3" value="2"></div></div>' +
      '<div class="row2"><div><label>Max Moves</label><input id="simMoves" type="number" min="10" max="50" value="24"></div>' + epsHtml + '</div>';
  } else {
    $('simFields').innerHTML = '<div class="row3"><div><label>Grid (Cols × Rows)</label><select id="simSize"><option value="3">3×3</option><option value="4" selected>4×4</option><option value="5">5×5</option></select></div><div><label>Starting Items</label><input id="simItems" type="number" min="4" max="14" value="8"></div><div><label>Target Tier</label><input id="simTarget" type="number" min="3" max="7" value="5"></div></div>' +
      '<div class="row2"><div><label>Move Slack</label><input id="simSlack" type="number" min="0" max="10" value="3"></div>' + epsHtml + '</div>';
  }
}
function runSim(){
  var g = $('simGame') ? $('simGame').value : 'match3';
  var eps = +$('simEps').value, payload = { episodes: eps };
  if(g === 'match3'){
    payload = { size: +$('simSize').value, moves: +$('simMoves').value, goal: +$('simGoal').value, ice: +$('simIce').value, crates: +$('simCrates').value, episodes: eps };
  } else if(g === 'block_blast'){
    payload = { size: +$('simSize').value, goal_lines: +$('simGoal').value, prefill: +$('simPrefill').value, slack: +$('simSlack').value, episodes: eps };
  } else if(g === 'bottle_sort'){
    payload = { colors: +$('simColors').value, capacity: +$('simCap').value, empty: +$('simEmpty').value, max_moves: +$('simMoves').value, episodes: eps };
  } else {
    var sz = +$('simSize').value;
    payload = { cols: sz, rows: sz, items: +$('simItems').value, target: +$('simTarget').value, slack: +$('simSlack').value, episodes: eps };
  }
  $('simGo').disabled = true; $('simVerdict').textContent = 'Training Q-Learning policy & simulating ' + g + ' episodes…';
  api('/api/sim/' + g, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  }).then(function(r){
    $('simGo').disabled = false;
    if(r.error){ $('simVerdict').textContent = r.error; return; }
    $('simVerdict').textContent = '✓ ' + r.verdict + ' (Q-table: ' + r.learned_states + ' states)';
    $('simOut').innerHTML = '<table class="atbl"><tr><th>Policy</th><th>Episodes</th><th>Win Rate</th><th>Near-Miss Rate</th><th>Avg Moves</th><th>Avg Score</th></tr>' +
      (r.policies || []).map(function(p){
        return '<tr><td><b>' + esc(p.policy) + '</b></td><td>' + p.episodes + '</td><td><b>' + p.win_rate_pct + '%</b></td><td>' + p.near_miss_rate_pct + '%</td><td>' + p.avg_moves + '</td><td>' + p.avg_score + '</td></tr>';
      }).join('') + '</table>';
  }).catch(function(e){ $('simGo').disabled = false; $('simVerdict').textContent = String(e); });
}
function runRag(){
  var q = ($('ragQ').value || '').trim();
  if(!q){ return; }
  api('/api/rag/search?q=' + encodeURIComponent(q)).then(function(r){
    $('ragMeta').textContent = 'Indexed creatives: ' + (r.indexed || 0) + ' · Mode: ' + (r.mode || 'tfidf_only') + ' · Top matches returned: ' + ((r.hits || []).length);
    $('ragOut').innerHTML = (r.hits && r.hits.length) ? ('<table class="atbl"><tr><th>Cosine Sim</th><th>Source</th><th>Game</th><th>Module</th><th>Style / Scene</th><th>Winning Hook</th></tr>' +
      r.hits.map(function(h){
        return '<tr><td><b>' + h.score + '</b></td><td><span class="chip ' + (h.source === 'human_approved' ? 'ok' : 'acc') + '">' + esc(h.source) + '</span></td><td>' + esc(h.game_name) + '</td><td>' + esc(h.module) + '</td><td>' + esc(h.style + ' / ' + h.scene) + '</td><td>' + esc(h.hook) + '</td></tr>';
      }).join('') + '</table>') : '<div class="empty">No matching winners found for this query yet.</div>';
  });
}
function guessFromName(name, kind){
  var base = name.replace(/\.[^.]+$/, '').toLowerCase(), parts = base.split('__');
  if(kind === 'audio'){ return ROLES.audio_events.indexOf(parts[0]) >= 0 ? { role: parts[0], tags: '', label: '' } : {}; }
  var roles = ROLES.image_roles.map(function(r){ return r.id; });
  if(roles.indexOf(parts[0]) < 0){ return {}; }
  return { role: parts[0], tags: parts.slice(1).join(', '), label: parts.length > 1 ? parts[parts.length - 1] : '' };
}
function stage(files){
  var host = $('staged');
  Array.prototype.forEach.call(files, function(f){
    var isGlb = /\.glb$/i.test(f.name) || f.type === 'model/gltf-binary';
    var kind = isGlb ? 'model3d' : (/^audio\//.test(f.type) || /\.(mp3|ogg|wav|m4a)$/i.test(f.name) ? 'audio' : 'image'), idx = STAGED.length; STAGED.push(f);
    var url = URL.createObjectURL(f), media = kind === 'image' ? '<img src="' + url + '" alt="">' : (kind === 'model3d' ? '' : '');
    var row = document.createElement('div'); row.className = 'stg'; row.id = 'stg' + idx; row.setAttribute('data-kind', kind);
    row.innerHTML = '<div class="thumb">' + media + '</div><div><div style="font-size:12px;color:var(--mut)">' + esc(f.name) + ' · ' + Math.round(f.size / 1000) + ' KB</div><div class="f"><select>' + roleOpts(kind, kind === 'audio' ? 'pop' : (kind === 'model3d' ? 'character_3d' : 'item')) + '</select><input placeholder="' + t('tags_s') + '"><input placeholder="' + t('name_s') + '"></div><div class="stgmsg hint"></div></div>';
    host.appendChild(row);
    var g = guessFromName(f.name, kind), fl = row.querySelectorAll('select,input');             // role/tag from filename: character__happy.png, tile__group-a__cat.png, pop.wav
    if(g.role){ fl[0].value = g.role; } if(g.tags){ fl[1].value = g.tags; } if(g.label){ fl[2].value = g.label; }
  });
  if(!$('upBtn') && STAGED.length){ var b = document.createElement('button'); b.id = 'upBtn'; b.className = 'primary'; b.style.marginTop = '10px'; b.textContent = t('upload'); b.onclick = uploadStaged; host.appendChild(b); }
}
function uploadStaged(){
  var pid = CUR_PACK, btn = $('upBtn'); btn.disabled = true; var jobs = [];
  STAGED.forEach(function(f, i){ var row = $('stg' + i); if(!row || row.getAttribute('data-done')){ return; } jobs.push([f, i, row]); });
  (function next(){
    var j = jobs.shift(); if(!j){ btn.disabled = false; STAGED = STAGED.map(function(f, i){ return $('stg' + i) && $('stg' + i).getAttribute('data-done') ? null : f; }); openPack(pid, true); loadPacks(true); return; }
    var f = j[0], row = j[2], fl = row.querySelectorAll('select,input'), kind = row.getAttribute('data-kind');
    var tg = fl[1].value.split(',').map(function(x){ return x.trim(); }).filter(Boolean), nf = 1, fp = 12;    // sprite strip: written as frames6 / fps10 as label (file name: character__idle__frames6__fps10.png)
    tg = tg.filter(function(x){ var m = /^frames(\d+)$/i.exec(x), n = /^fps(\d+)$/i.exec(x); if(m){ nf = +m[1]; return false; } if(n){ fp = +n[1]; return false; } return true; });
    var url = '/api/pack/' + pid + '/upload?kind=' + kind + '&role=' + encodeURIComponent(fl[0].value) + '&tags=' + encodeURIComponent(tg.join(',')) + '&label=' + encodeURIComponent(fl[2].value) + (kind === 'image' && nf > 1 ? '&frames=' + nf + '&fps=' + fp : '');
    fetch(url, { method: 'POST', body: f }).then(function(r){ return r.json(); }).then(function(r){
      var m = row.querySelector('.stgmsg'); if(r.error){ m.style.color = 'var(--bad)'; m.textContent = r.error; } else { m.style.color = 'var(--ok)'; m.textContent = t('uploaded'); if(r.scan_issues && r.scan_issues.length){ m.style.color = '#c98a1b'; m.textContent += ' ! ' + r.scan_issues.map(function(i){ return AF_LABEL[i.id] || i.id; }).join(', ') + ' (Fix Assets can handle it)'; } row.setAttribute('data-done', '1'); row.style.opacity = .5; }
      next();
    }).catch(function(e){ row.querySelector('.stgmsg').textContent = String(e); next(); });
  })();
}
init();
