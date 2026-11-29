# EpochPact — UI için tek özellik ve değer kataloğu

Ana veri dosyası: [ui/catalog.json](../ui/catalog.json). Bu rehber ve JSON,
[tools/export_ui_catalog.py](../tools/export_ui_catalog.py) ile aynı metadata'dan üretilir.
Native komutlar, Python API'leri, parametre sınırları, nötr başlangıç değerleri,
kalıcılık, gerçek seçenek ID'leri ve kaynak dosyalar burada bir arada.

Üretim: `2026-10-12T01:22:59+07:00`; oyun okumalarının zamanı: `2026-10-08T11:35:03+07:00` (Asia/Bangkok).
`default` nötr/başlangıç değeridir; `liveState`/`currentValues` yalnız tarihli okumadır.
JSON yüklemek hiçbir ayarı oyuna uygulamaz; kayıtlı mod profili oluşturmaz.

## İçerik

| Katalog | Adet |
|---|---:|
| Panel kontrolü / işlem | 242 |
| SP stat türü | 134 |
| Hazır stat adı | 72 |
| Doğrulanmış C satırı | 206 |
| C satırlarının farklı temel full key'i | 169 |
| AT tag adı | 30 |
| Ailment ID | 151 |
| Kampanya tamamlama kapsamındaki görev | 85 |
| Gerçek waypoint | 109 |
| Monolith timeline | 10 |
| Lens | 12 |
| Prophecy ödül asset'i | 123 |

## JSON alanları

| Alan | UI kullanımı |
|---|---|
| `groups`, `controls` | Türkçe panel grupları, sabit kontrol ID'si, widget, komut şablonu, Python API, cevap biçimi, parametreler, reset ve kalıcılık. |
| `characterStats.properties` | 134 SP adı ve gerçek ID. |
| `characterStats.aliases` | 72 hazır isim; full key, hangi mode'a yazdığı, birim dönüşümü ve reset komutu. |
| `characterStats.sheetRows` | 206 satır; full key, secondary modifier, paylaşılmış key, display/cap/derived metadata ve raw komutlar. |
| `characterStats.tags`, `ailments`, `displayTypes` | AT bitleri, AilmentID ve oyun format kodları. |
| `referenceEnums` | AbilityID, ConditionalDamageProperty, TrackerPropertyID, IdolAltarPropertyID; QuestType/QuestState/chapter ve farklı rarity enum'ları. |
| `optionCatalogs` | Filtrelenmiş 85 kampanya görevi / 109 waypoint; 10 timeline; 123 ödül; 12 lens; faction/rank verileri. |
| `liveState` | Ham ve tarihli session/progression/Monolith/CoF/faction okumaları. İşlemden önce yeniden oku. |
| `currentValues` | `status` içinde bildirilen genel ayarların tarihli değerleri; nihai combat toplamları değildir. |
| `researchOnly` | MG/Weaver yazma işlemleri ve kalıcı profiller için hazır olmayan kısımların durumu. |
| `referenceFiles`, `sources` | Derin araştırma ve runtime dump kaynağı/hash'i. |

## UI'nin izleyeceği kurallar

1. `sessionread` ile geçişin bittiğini doğrula; değişiklikler offline karakterde yapılır.
2. Kalıcı işlemlerin `save_id` değerini güncel `progressread`/ilgili modül okumasından al; örnek `0` kimliğini sabitleme.
3. Native IPC tek kanaldır. İstekleri sıraya koy; aynı anda birden çok komut yazma.
4. JSON cevaplı işlemlerde `ok` kontrol et, hata/backup bilgisini göster. Text cevaplı stat/genel komutları JSON sanarak parse etme.
5. `actor` stat ayarlarını aktör/karakter/harita yenilenmesinde uzlaştır; `session` çarpanlarını yeniden başlatınca istenen profil ile uygula.
6. `game_save` butonlarını profil yüklenince otomatik tekrar çalıştırma. Bunlar ilerleme, ödül veya bakiye değiştirir.
7. Aynı `sharedKey`/`statBinding` için iki ayrı kalıcı katkı oluşturma. `speed`, `stat movespeed` ve raw Movespeed aynı mod kaydını kullanır.
8. Katalogları/scene taramalarını ihtiyaç olduğunda yenile; her frame tekrar isteme.

Login/karakter seçimindeki bağlantı okumaları ve `playoffline`, yüklü offline aktör koşulu istemez.
Kontrolün `requirements` alanını kullan; tüm kontrolleri yalnız InGame durumunda açma.

### C satırlarının durumu

206 eşleme son doğrulanmış C ekranı çıktısından alındı. Son okumada C sheet instance'ı mevcut değildi.
`sheetSource.kind` ve `rowIdsValidForCurrentPlayer` kaynağı açıkça taşır.
Önceki satırların cached yazıları canlı değer gibi verilmez.
`setCommand`/`readCommand` full key ile `statraw` kullanır.
C paneli normal kullanımda hazır olduğunda `sheetstats` ile yeni Row ID'leri alınabilir.
Stored `rowIdAtCapture` değerlerini yeni oyuna körlemesine gönderme.

`added` düz katkı, `increased` yüzde artış katkısı, `more` ek çarpan katkısıdır.
Üçünde de nötr değer **0**. `more 0.5` ×1.5, `more -0.5` ×0.5 demektir;
`increased` ve `more` alt sınırı −1. Nihai karakter statını doğrudan atamıyorsun.
Armor mitigation, cap, quotient/inverse, attack rate ve koşullu/derived satırlar
oyunun hesabını izler. Level/XP/isim ve level'dan türeyen minion power combat
modifier editor'ün dışında. `tags` PlayerProperty/AbilityProperty için indeks olabilir;
AT bitlerini bu indekslere OR'lama. Secondary modifier full key'leri JSON'da ayrı.

### Birim örnekleri

| UI isteği | Gönderilecek değer / komut |
|---|---|
| Tüm dirençlere +65 yüzde puan | `stat allres 0.65` |
| Strength'e +80 katkı | `stat strength 80` |
| Bow / melee attack speed +500% increased | `stat bowattackspeed 5` / `stat meleeattackspeed 5` |
| Parry +50 yüzde puan | `stat parry 0.5` |
| Damage reflected +1000% | `stat reflect 10` |
| +25% increased / +50% more | `increased 0.25` / `more 0.5` |
| CoF düşman çift drop %65 | `cofdouble enemy 65` (100'e bölünmez) |
| CoF T7 x5 | `coft7mult 5` (katsayı, yüzde değildir) |

Yalnız `fraction` birimli alias'larda UI yüzde değeri /100 yapılır.
Diğer `raw_game_units` değerlerinin tümünü yüzde gibi dönüştürme.
`displayTypes` format bilgisi girdi birimiyle aynı şey değildir. Reference enum
ID'leri kendi türüne aittir; ItemRarity ve ItemCreationRarityGroup numaraları karıştırılmaz.

## Genel oyun ayarları

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `xp` — Öldürme / mote XP çarpanı | `xp {value}` | value: 1…100 | 1 | Oturum |
| `gold` — Yerden toplanan altın çarpanı | `gold {value}` | value: 1…100 | 1 | Oturum |
| `bones` — Ancient Bones çarpanı | `bones {value}` | value: 1…100 | 1 | Oturum |
| `amber` — Memory Amber kazanım çarpanı | `amber {value}` | value: 1…100 | 1 | Oturum |
| `drops` — Genel eşya drop adedi çarpanı | `drops {value}` | value: 1…25 | 1 | Oturum |
| `density` — Monster density | `density {value}` | value: 1…5 | 1 | Oturum |
| `rarity` — Temel rarity yükseltme çarpanı | `rarity {value}` | value: 1…10 | 1 | Oturum |
| `lprolls` — Legendary Potential zar sayısı | `lprolls {value}` | value: 1…1000 | 1 | Oturum |
| `fpdrops` — Düşen eşyaların Forging Potential çarpanı | `fpdrops {value}` | value: 1…10 | 1 | Oturum |
| `uniqueroll` — Unique minimum roll | `uniqueroll {value}` | value: 0…100 | 0 | Oturum |
| `weaverswill` — Weaver's Will çarpanı | `weaverswill {value}` | value: 1…10 | 1 | Oturum |
| `weaversdrop` — Weaver's Will Unique payı | `weaversdrop {value}` | value: 0…100 | 0 | Oturum |
| `weaversupgrades` — Weaver's Will yükseltme hızı | `weaversupgrades {value}` | value: 1…10 | 1 | Oturum |
| `weaver_affixes` — Weaver's Will affix'leri | `weaveraffixes {ids}` | ids: liveState.lootread.affixes.id | none | Oturum |
| `weaver_read` — Weaver's Will ayarları | `weaverread` | — | — | Okuma |
| `speed` — Hareket hızı çarpanı | `speed {value}` | value: 1…5 | 1 | Yüklü aktör |
| `cooldown` — Cooldown / charge hız çarpanı | `cooldown {value}` | value: 1…10 | 1 | Oturum |
| `idolprefixes` — İdol prefix sayısı | `idolprefixes {value}` | value: 1…3 | 1 | Oturum |
| `idolsuffixes` — İdol suffix sayısı | `idolsuffixes {value}` | value: 1…3 | 1 | Oturum |
| `idolmax` — İdollerde her zaman en fazla affix | `idolmax {value}` | value: 0…1 | 0 | Oturum |
| `enchanteruses` — Woven Echo istasyonlarının kullanım hakkı | `enchanteruses {value}` | value: 1…40 | 1 | Oturum |
| `density_read` — Density ölçümü | `densityread` | — | — | Okuma |

- **Öldürme / mote XP çarpanı:** GainExpFromEnemyOrMote kazancı; görev XP ödüllerini çarpmaz. Reset: `xp 1`.
- **Yerden toplanan altın çarpanı:** Normal altın pickup kazancına uygulanır. Reset: `gold 1`.
- **Ancient Bones çarpanı:** GroundItemManager.dropAncientBoneForPlayer miktarını çarpar (yuvarlar, en fazla Int32): yerdeki yığın büyük sayıyı gösterir, toplayınca o kadar gelir. Harcama ve mevcut kemikler değişmez. Reset: `bones 1`.
- **Memory Amber kazanım çarpanı:** The Woven üyesinin kazandığı Memory Amber'a (faction favor) uygulanır; o amber ile gelen itibar da artar. Reset: `amber 1`.
- **Genel eşya drop adedi çarpanı:** ItemDrop.itemMultiplier; CoF düşman hook'u ile ortak dispatcher. Reset: `drops 1`.
- **Monster density:** Gelecekteki uygun normal paketlerin ortalama boyutu; mevcut paketler değişmez, boss/özel spawn hariç. Reset: `density 1`.
- **Temel rarity yükseltme çarpanı:** Her normal rarity roll'unu (x−1)/x ihtimalle bir kademe yükseltir; Exalted/T7 kontrolü ayrı. Reset: `rarity 1`.
- **Legendary Potential zar sayısı:** ItemData.RollLegendaryPotential en fazla bu kadar atılır ve en yüksek sonuç tutulur; oyunun kendi atışını aşmaz (MaxLegendaryPotential'a ulaşınca durur). Çağıranlar: RollLegendaryProperties (düşüşler, ödüller, cocoon'lar) ve oyunun diğer LP atışları. Weaver's Will Unique'leri (tür önce seçilir) ve mevcut eşyalar değişmez. Reset: `lprolls 1`.
- **Düşen eşyaların Forging Potential çarpanı:** GenerateItems.rollForgingPotential sonucunu çarpar (yuvarlar), en fazla 63: oyunun gerçek sınırı (ItemData.SetForgingPotential 63'e keser, kayıt biçimi de daha fazlasını tutmaz; MaxForgingPotential sabiti 255 dese de). Yeni Normal/Magic/Rare/Exalted eşyalar: düşüşler, ödüller, Nemesis, Rage of Morditas, Spawn Items (GenerationContext Normal/Nemesis/RageOfMorditas); dükkân ve kumarbaz eşyaları (Shop/Gambler/SoulGambler) ve mevcut eşyalar değişmez. Reset: `fpdrops 1`.
- **Unique minimum roll:** GenerateItems.RollBaseItem bir Unique, Set ya da Legendary yaptıktan sonra her roll (0-255) aralığın en iyi (100−n)%'sine taşınır, yeri korunur; hangi ucun iyi olduğunu oyunun MaxRollIsBestForUniqueRollID'si söyler (implicit'lerde yüksek). 100 her değer en iyi, 0 kapalı. Kumarbazlar (rollItemFor*Gambling), craft ile yeniden atılan değerler, benzer-eşya ödülleri ve mevcut eşyalar değişmez. Reset: `uniqueroll 0`.
- **Weaver's Will çarpanı:** ItemData.RollWeaversWill sonucunu çarpar (yuvarlar), oyunun üst sınırı 28'i aşmaz. Tek çağıran RollLegendaryProperties: düşüşler/ödüller (RollBaseItem), açılan cocoon'lar (RevealCocoonedUnique) ve diğer yeniden roll yolları. Mevcut eşyalar değişmez. Reset: `weaverswill 1`.
- **Weaver's Will Unique payı:** Rastgele seçilen Unique'lerin yüzde kaçının Weaver's Will Unique olacağı; aynı eşya türü, seviye ve düşme kurallarına uyan bir Weaver's Will Unique varsa UniqueList.rollUnique önce onu ister. Oyunun kendi payı yaklaşık %4; 0 kapalı. Reset: `weaversdrop 0`.
- **Weaver's Will yükseltme hızı:** CharacterMutator.UpgradeRandomWeaversWillItem her çağrıda bu kadar çalışır (küsurat şans olarak). Oyun bu çağrıyı yakındaki bir öldürmenin zarı tutunca, en fazla 15 saniyede bir yapar; her yükseltme 1 Weaver's Will harcar. Reset: `weaversupgrades 1`.
- **Weaver's Will affix'leri:** SpendWeaversWillToUpgrade sırasında T7 altındaki istenmeyen affix'ler geçici olarak T7 tutulur (istenen biri T7 altındaysa) ve GetEligibleAffixes listesi istenenlere süzülür (uyan biri varsa); gerçek tier'lar affix kimliğiyle geri yazılır ve eşya verisi yeniden oluşturulur. En fazla 64 ID; none kapalı. Reset: `weaveraffixes none`.
- **Weaver's Will ayarları:** weaverread: pay, hız, istenen affix'ler ve sayaçlar (salt okunur).
- **Hareket hızı çarpanı:** Movespeed increased katkısı = x−1; movespeed alias/raw stat ile aynı full key'i paylaşır. Reset: `speed 1`.
- **Cooldown / charge hız çarpanı:** Normal charge tick hızını ve cooldown sorgusunu ölçekler. Reset: `cooldown 1`.
- **İdol prefix sayısı:** GenerateItems.GenerateAffixes sonrası, dükkân ve kumarbaz dışındaki her benzersiz olmayan idol ve idol altarı (düşüşler, ödüller, Nemesis, Spawn Items) oyunun verdiğinden en fazla n−1 fazla prefix alır: idol 1–n, Rare altar 2–(n+1); ekler oyunun IsValidAffix, AffixWeighting ve RollTier kurallarıyla seçilir (Weaver idolde Weaver affix'leri de), eşya verisi yeniden oluşturulur. Heretical idoller değişmez; 1 oyunun kendisi. Reset: `idolprefixes 1`.
- **İdol suffix sayısı:** Aynısı suffix'ler için: her idol 1 ile bu sayı arasında, her Rare idol altarı 2 ile bu sayının bir fazlası arasında suffix alır; 1 oyunun kendisi. Reset: `idolsuffixes 1`.
- **İdollerde her zaman en fazla affix:** Açıkken her yeni idol tam İdol prefix / suffix sayısı kadar affix alır (altar bir fazlası), 1 ile o sayı arasında değil. Reset: `idolmax 0`.
- **Woven Echo istasyonlarının kullanım hakkı:** Sınırlı kullanımlı her Woven Echo istasyonunun (ZoneRestrictedCraftingManager CraftingType 1-7: Woven Enchanter, set eşyaları parçalayan sunak, Glyph of Insight değişimi, echo takası, attribute değişimi, Unique reroll, LP rastgeleleştirme) maxUses değeri oyunun CalculateMaxUses sonucunun bu katı olur; karşılaşılan her istasyonda ve o an sahnede olanda geçerli (OnUsesChanged ile pencere güncellenir). Bedeller ve craft'ın kendisi oyununki; 1 oyunun kendisi. Reset: `enchanteruses 1`.
- **Density ölçümü:** Paket/generator/planlanan-gözlenen spawn ve dışlama sayaçları.

## C ekranı / karakter statları

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `build_immortalplayer` — Cannot die | `buildset immortalplayer {value}` | value: 0…1 | 0 | Oturum |
| `sheet_catalog` — Tüm C satırlarını oku | `sheetstats` | — | — | Okuma |
| `sheet_row` — C satırı düzenleyici | `sheetstat {row} {mode} {value}` | row: fresh sheetstats row ID; mode: added/increased/more; value: -3.4028234663852886e+38…3.4028234663852886e+38 | 0 | Yüklü aktör |
| `raw_stat` — Full-key stat düzenleyici | `statraw {sp} {tags} {special} {extra} {mode} {value}` | sp: characterStats.properties.id; tags: -2147483648…2147483647; special: 0…255; extra: -2147483648…2147483647; mode: added/increased/more; value: -3.4028234663852886e+38…3.4028234663852886e+38 | 0 | Yüklü aktör |
| `stat_alias` — Hazır stat adları | `stat {name} {value}` | value: -3.4028234663852886e+38…3.4028234663852886e+38 | 0 | Yüklü aktör |
| `stat_reset` — Tüm mod stat katkılarını kaldır | `statreset` | — | — | Yüklü aktör |
| `stat_restore` — Hatırlanan karakter bonuslarını geri yükle | `statrestore` | — | — | Yüklü aktör |
| `sheet_open` — C panelini aç / kapat | `sheetopen {value}` | value: 0…1 | — | Görünüm |
| `resistance_labels` — Direnç yazılarını oku | `sheetread` | — | — | Okuma |

- **Cannot die:** You take damage as usual, but lethal damage cannot kill you: your health stops at 1 and regenerates from there (the game's own cannot-die state, as for immortal minions). Offline play only. Reset: `buildset immortalplayer 0`.
- **Tüm C satırlarını oku:** 206 doğrulanmış satır; güncel sheet instance gerektiğinde kullanılabilir.
- **C satırı düzenleyici:** Mod katkısını değiştirir. Secondary modifier için sheetstat {row} modifier {mode} {value}. Row ID instance'a aittir. Reset: `sheetstat {row} reset`.
- **Full-key stat düzenleyici:** 134 SP; kimlik SP/tags/special/extra. increased/more >= −1; nötr katkı tüm modlarda 0. Player/AbilityProperty tags indeks olabilir. Reset: `statraw {sp} {tags} {special} {extra} reset`.
- **Hazır stat adları:** characterStats.aliases içindeki isim/mode/birimleri kullan. Okumak için stat {name}. Reset kaynağı: `characterStats.aliases[name].resetCommand`.
- **Tüm mod stat katkılarını kaldır:** Yalnız EpochPact'in sahip olduğu kayıtları kaldırır; aynı key'i kullanan tüm UI kontrollerini yenile.
- **Hatırlanan karakter bonuslarını geri yükle:** Yüklü karakter için hatırlanan bonusları yeniden uygular (yeniden başlatma veya karakter yükleme sonrası); oyunda zaten olanları göndermez.
- **C panelini aç / kapat:** Normal UIBase aç/kapat; salt veri yenilemesi değildir.
- **Direnç yazılarını oku:** Yedi TMP_Text; sheet kapalı/yoksa kullanılamaz, inactive label eski olabilir.

## Loot ve toplama

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `pickup_radius` — Auto pickup radius | `pickupradius {value}` | value: 0…60 | 0 | Oturum |
| `pickup_radius_read` — Pickup radius status | `pickupradius` | — | — | Okuma |
| `pickup_interval` — Auto pickup interval | `pickupinterval {value}` | value: 0.25…10 | 0.25 | Oturum |
| `remotepickup` — Uzaktan toplama | `remotepickup {value}` | value: 0…1 | 0 | Oturum |
| `stashpickup` — Toplarken sandık sekmesine | `stashpickup {value}` | value: 0…1 | 0 | Oturum |
| `loot_log` — Recent pickups | `lootlog` | — | — | Okuma |
| `loot_log_clear` — Clear recent pickups | `lootlogclear` | — | — | Görünüm |
| `affix_info` — Affix shard details | `affixinfo {id}` | id: 0…65535 | — | Okuma |
| `pickup_now` — Pick up everything now | `pickupnow` | — | — | Görünüm |
| `autopickup` — Otomatik pickup | `autopickup {value}` | value: 0…1 | 0 | Oturum |
| `loot_read` — Akıllı toplama durumu / affix kataloğu | `lootread` | — | — | Okuma |
| `loot_mode` — Toplama modu | `lootmode {mode}` | mode: all/filter/quality/materials | all | Oturum |
| `loot_lp` — Unique minimum LP | `lootlp {value}` | value: 0…4 | 2 | Oturum |
| `loot_ww` — Minimum Weaver's Will | `lootww {value}` | value: 0…28 | 0 | Oturum |
| `loot_t7` — T7 eşya toplama | `loott7 {value}` | value: 0…1 | 1 | Oturum |
| `loot_filter` — Quality modunda loot filtresine uy | `lootfilter {value}` | value: 0…1 | 1 | Oturum |
| `loot_affixes` — Aranan T7 affix ID'leri | `lootaffixes {ids}` | ids: liveState.lootread.affixes.id | none | Oturum |
| `loot_category` — Toplama kategorisi | `lootcategory {category} {value}` | category: materials/gold/potions/xp/favor/bones/amber; value: 0…1 | 1 | Oturum |
| `loot_reset` — Toplama seçimlerini sıfırla | `lootreset` | — | — | Oturum |
| `loot_autoshatter` — Shatter what the filter hides | `autoshatter {value}` | value: 0…1 | 0 | Oturum |
| `loot_shatterquiet` — Hide shatter notices | `autoshatterquiet {value}` | value: 0…1 | 0 | Oturum |
| `tier_filter_colors` — More loot filter colours | `tierset filtercolors {value}` | value: 0…1 | 0 | Oturum |
| `tier_name_colors` — Colours in loot filter rule names | `tierset namecolors {value}` | value: 0…1 | 1 | Oturum |

- **Auto pickup radius:** Limits auto pickup to 1–60 game units around your character. At 0, every drop the game has loaded in the current area is collected. Auto pickup pauses while an item tooltip is shown. Reset: `pickupradius 0`.
- **Pickup radius status:** Read the current pickup radius.
- **Auto pickup interval:** How often auto pickup scans for drops: from 0.25 s (default) to 10 s. Longer intervals reduce system load. When the game reports a full inventory, equipment pickup pauses until you open and close your inventory; gold, potions, tomes, bones, materials and everything else continue to be collected. Reset: `pickupinterval 0.25`.
- **Uzaktan toplama:** GroundItemLabel.ClickedItem: tıklanan eşya, yer kaydı karakterin ayağına ödünç taşınarak oyunun requestPickup'ıyla yerinde alınır; oyun almazsa (envanter dolu) kendi yürüyüşü devam eder. Reset: `remotepickup 0`.
- **Toplarken sandık sekmesine:** Toplanan eşya bir sonraki karede, oyunun StashItemContainer.GetTabIndexForTryAddItem ile seçtiği sekmenin (ya da klasörünün) Tab Priority koşulları StashPriority.Match ile tutuyorsa o sekmeye taşınır; tutmuyorsa, sekme doluysa ya da sandık yüklenmediyse envanterde kalır. Reset: `stashpickup 0`.
- **Recent pickups:** Recent item and gold pickups, by you or Auto Pickup: name, rarity and the loot filter rule that matched (the same number the game shows with Item rule numbering). Reading it does not change the game.
- **Clear recent pickups:** Clear the recent pickups list. Items and gold are unchanged.
- **Affix shard details:** What an affix shard's affix does: prefix or suffix, level, the item types it rolls on and the game's value text for each tier. Reading it does not change the game.
- **Pick up everything now:** Collect every drop the game has loaded right now, ignoring the radius. Your pickup rules, categories, loot filter and inventory space still apply. Runs across several frames.
- **Otomatik pickup:** Normal pickup API'leri; eşya, altın, potion, tome ve bone. Tarama aralığı 0,25 saniye. Reset: `autopickup 0`.
- **Akıllı toplama durumu / affix kataloğu:** Seçimler ve sayaçlar; runtime affix ID/ad listesi. acceptedRequests envantere giriş garantisi değildir. API: `tools.loot_crafting_backend.loot_read()`.
- **Toplama modu:** all: tüm eşyalar; filter: mevcut loot filtresi; quality: Unique LP veya seçilen T7; materials: shard/rune/glyph. autopickup ayrıca açılır. API: `tools.loot_crafting_backend.loot_mode(mode)`. Reset: `lootmode all`.
- **Unique minimum LP:** Yalnız quality modu; LP eşiği, Weaver's Will eşiği (loot_ww) ve T7 koşulu OR olarak birleştirilir. API: `tools.loot_crafting_backend.minimum_lp(value)`. Reset: `lootlp 2`.
- **Minimum Weaver's Will:** Yalnız quality modu; Weaver's Will'i en az bu kadar olan Unique de toplanır (0 = kapalı). Weaver's Will'li Unique'in LP'si 0'dır; LP eşiği tek başına onu toplamaz. Üst sınır oyunun ItemData.MaxWeaversWill değeridir. API: `tools.loot_crafting_backend.minimum_ww(value)`. Reset: `lootww 0`.
- **T7 eşya toplama:** Quality moduna aittir; filter modu filtreye her zaman uyar. API: `tools.loot_crafting_backend.t7(value)`. Reset: `loott7 1`.
- **Quality modunda loot filtresine uy:** Quality moduna aittir; filter modu filtreye her zaman uyar. API: `tools.loot_crafting_backend.respect_filter(value)`. Reset: `lootfilter 1`.
- **Aranan T7 affix ID'leri:** Virgülle ayrılmış en fazla 64 runtime affix ID; none herhangi bir T7 demektir. T7 açık olmalı. API: `tools.loot_crafting_backend.affixes_csv(ids)`. Reset: `lootaffixes none`.
- **Toplama kategorisi:** Crafting materyali, altın, potion, XP/Favor tome ve bone ayrı seçilir; kategori ayarı auto pickup'ı açmaz. API: `tools.loot_crafting_backend.category(category, value)`. Reset: `lootcategory {category} 1`.
- **Toplama seçimlerini sıfırla:** Seçimler all/default olur; autopickup açık/kapalı durumu ayrıca kontrol edilir. API: `tools.loot_crafting_backend.reset_loot()`.
- **Shatter what the filter hides:** Items your loot filter hides on the ground are shattered at once, with the game's own Rune of Shattering rule and without using a rune: their shards go to your materials. Uniques, Sets, Legendaries, idols and items without affixes are left alone. Nothing happens without an active filter. API: `tools.loot_crafting_backend.auto_shatter(value)`. Reset: `autoshatter 0`.
- **Hide shatter notices:** No notice on the left for the shards of items shattered automatically. Shards you pick up yourself keep theirs. API: `tools.loot_crafting_backend.shatter_quiet(value)`. Reset: `autoshatterquiet 0`.
- **More loot filter colours:** 26 more colours in the game's loot filter window for label and beam colours (pinks, violets, blues, teals, greens, golds, oranges, reds, browns and greys), after the game's own. A filter saved with one of them shows the game's last colour where EpochPact does not run. Off: the game's own colours. Reset: `tierset filtercolors 0`.
- **Colours in loot filter rule names:** Colour words in your loot filter rule names: put a colour tag before a word and a closing colour tag after it, or bold, italic, underline and strikethrough tags (examples below). Colours: red, blue, green, yellow, orange, purple, white, black or a #RRGGBB code. The game's filter window and the rule line in item tooltips show them; other tags stay plain text. Off: the game's own display. Reset: `tierset namecolors 1`.

## Crafting

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `craft_read` — Crafting önizleme / durum | `craftread` | — | — | Okuma |
| `craft_materials_read` — Crafting material stock | `craftmaterialsread` | — | — | Okuma |
| `craft_materials` — Maximize crafting materials | `craftmaterials {save_id} {value}` | value: 1…1000000 | 10000 | Oyun kaydı |
| `craft_fp` — FP maliyet katsayısı | `craftfp {value}` | value: 0…1 | 1 | Oturum |
| `craft_t7` — Craft affixes up to T7 | `craftt7 {value}` | value: 0…1 | 0 | Oturum |
| `craft_corrupted` — Craft corrupted items | `craftcorrupted {value}` | value: 0…1 | 0 | Oturum |
| `craft_exalted` — Add new affixes to Exalted items | `craftexalted {value}` | value: 0…1 | 0 | Oturum |
| `craft_hope` — Glyph of Hope FP koruma ihtimali | `crafthope {value}` | value: 0…100/reset | — | Oturum |
| `craft_despair` — Glyph of Despair seal ihtimali | `craftdespair {value}` | value: 0…100/reset | — | Oturum |
| `craft_shards` — Craft sırasında affix shard koru | `craftshards {value}` | value: 0…1 | 0 | Oturum |
| `craft_runes` — Craft runes | `craftrunes {value}` | value: 0…1 | 0 | Oturum |
| `craft_glyphs` — Craft glyphs | `craftglyphs {value}` | value: 0…1 | 0 | Oturum |
| `craft_level` — Craft level | `craftlevel {value}` | value: 0…1 | 0 | Oturum |
| `craft_forge` — Forge selected item | `craftforge {save_id}` | — | — | Oyun kaydı |
| `craft_custom_catalog` — Load workshop templates | `craftmods` | — | — | Okuma |
| `craft_custom` — Create custom gear | `craftmix {save_id} {template_id} {affixes} {perfect} {modifiers}` | template_id: -1…65535; affixes: single_token; perfect: 0…1; modifiers: optional_single_token | — | Oyun kaydı |
| `craft_tiers` — Change affix tiers and values | `crafttiers {save_id} {tiers}` | tiers: single_token | — | Oyun kaydı |
| `item_lp_read` — Load items with Legendary Potential | `lpread` | — | — | Okuma |
| `item_lp` — Change Legendary Potential | `setlp {save_id} {changes}` | changes: single_token | — | Oyun kaydı |
| `spawn_list` — Load spawnable items | `spawnlist` | — | — | Okuma |
| `spawn_item` — Spawn item | `spawnitem {save_id} {item} {rarity} {lp} {item_level} {count}` | item: single_token; rarity: 0…3; lp: -1…4; item_level: 1…100; count: 1…20 | — | Yüklü aktör |
| `spawn_custom` — Spawn with chosen affixes | `spawncustom {save_id} {item} {affixes} {item_level} {count}` | item: single_token; affixes: single_token; item_level: 1…100; count: 1…20 | — | Yüklü aktör |
| `craft_reset` — Crafting ayarlarını normale döndür | `craftreset` | — | — | Oturum |

- **Crafting önizleme / durum:** Normal forge eligibility, eşya/affix/FP, shard craft maliyet aralığı ve glyph ihtimalleri; kesin RNG sonucu vermez. Rune/Insight maliyet aralığı gösterilmez. API: `tools.loot_crafting_backend.craft_read()`.
- **Crafting material stock:** Read current native affix shard, rune and glyph quantities. Legacy/obsolete materials and affixes without a shard are excluded. API: `tools.loot_crafting_backend.materials_read()`.
- **Maximize crafting materials:** Raise each current crafting shard, rune and glyph to at least the chosen quantity. Existing higher quantities are kept. Creates a recovery backup; the normal offline stash save retains these quantities without the mod. Shared stash characters share this stock. API: `tools.loot_crafting_backend.maximize_materials(save_id, value)`.
- **FP maliyet katsayısı:** 0 ücretsiz, 1 normal; örnek 0.5 yarı maliyet, yukarı yuvarlanır. FP üretmez, native eligibility korunur. API: `tools.loot_crafting_backend.fp_factor(value)`. Reset: `craftfp 1`.
- **Craft affixes up to T7:** Upgrade existing unsealed T5 and T6 affixes one tier at a time with their shards. Stops at T7. T6/T7 upgrades use plain shards or Basic Glyph of Hope; other glyphs retain normal limits. Material, FP and level requirements remain. API: `tools.loot_crafting_backend.allow_t7(value)`. Reset: `craftt7 0`.
- **Craft corrupted items:** Craft a corrupted item in the forge as before it was corrupted. It has no Forging Potential left, so a craft costs none (the forge shows 1), and the item stays corrupted. API: `tools.loot_crafting_backend.allow_corrupted(value)`. Reset: `craftcorrupted 0`.
- **Add new affixes to Exalted items:** Let a shard add a new affix to an Exalted item that has a free place, as on a Rare item. The game's limits stay: two prefixes, two suffixes, Forging Potential and level. The item stays Exalted and the new affix starts at T1. API: `tools.loot_crafting_backend.allow_exalted(value)`. Reset: `craftexalted 0`.
- **Glyph of Hope FP koruma ihtimali:** Yüzde 0–100 veya reset; native glyph/affix uygunluğu gerekir. Despair T1–T4; Greater Hope ayrı desteklenmez. API: `tools.loot_crafting_backend.glyph_chance("hope", value)`. Reset: `crafthope reset`.
- **Glyph of Despair seal ihtimali:** Yüzde 0–100 veya reset; native glyph/affix uygunluğu gerekir. Despair T1–T4; Greater Hope ayrı desteklenmez. API: `tools.loot_crafting_backend.glyph_chance("despair", value)`. Reset: `craftdespair reset`.
- **Craft sırasında affix shard koru:** Gerçekten tüketilen bir shardı normal AddShard API ile geri verir. API: `tools.loot_crafting_backend.preserve_shards(value)`. Reset: `craftshards 0`.
- **Craft runes:** Local normal forge only; other item and equipment rules remain. API: `tools.loot_crafting_backend.preserve_runes(value)`. Reset: `craftrunes 0`.
- **Craft glyphs:** Local normal forge only; other item and equipment rules remain. API: `tools.loot_crafting_backend.preserve_glyphs(value)`. Reset: `craftglyphs 0`.
- **Craft level:** Local normal forge only; other item and equipment rules remain. API: `tools.loot_crafting_backend.bypass_level(value)`. Reset: `craftlevel 0`.
- **Forge selected item:** Perform exactly one normal craft on the current game forge selection. Requires an eligible item/material and matching offline character; snapshot before craft. API: `tools.loot_crafting_backend.forge(save_id)`.
- **Load workshop templates:** Read the game's public Unique/Set templates and affix names. Does not create or modify items. API: `tools.build_backend.workshop_catalog()`.
- **Create custom gear:** Replace the selected forge item with a recovery backup. Combine a template, regular affixes (T1-T8, any of them T8, with a chosen or random roll) and up to 64 individual Unique/Set modifier lines. Mixed modifiers use one affix slot and require EpochPact plus workshop-recipes.txt on every installation; restore original gear before uninstalling. API: `tools.build_backend.custom(save_id, template_id, affixes, perfect, modifiers='none')`.
- **Change affix tiers and values:** Change the tiers and values of the affixes already on the item in the game's forge (T1-T8, any of them T8; a value 0-100% of the tier's range, as ID:tier:value), without making a new item. The rest of the item stays. Creates a recovery backup. API: `tools.build_backend.tiers(save_id, tiers)`.
- **Load items with Legendary Potential:** Read the Uniques in your inventory that can have Legendary Potential. Changes nothing.
- **Change Legendary Potential:** Change the Legendary Potential of Uniques in your inventory, from 0 to 4, without making a new item. Rolls and the rest of the item stay. Sets, Legendaries and Uniques the game gives no Legendary Potential are not listed. Creates a recovery backup. API: `tools.build_backend.set_legendary_potential(save_id, changes)`.
- **Load spawnable items:** Read the base items, Uniques and Sets the game can make. Does not create items.
- **Spawn item:** The game makes the chosen base item, Unique or Set with its own rules and drops it next to your character, like a monster drop. Base items: Normal, Magic, Rare or Exalted. Uniques: the game's Legendary Potential roll or a chosen 0-4 (Weaver's Will Uniques and Sets roll their own). Item level 1-100, up to 20 at a time. Nothing is saved until you pick the items up.
- **Spawn with chosen affixes:** The game makes the chosen base item (gear, idol or idol altar) with the affixes you choose, each with its tier (any of them can be T8), and drops it next to your character. Up to twelve affixes, item level 1-100, up to 20 at a time. Nothing is saved until you pick the items up.
- **Crafting ayarlarını normale döndür:** FP=1, doğal glyph şansları, normal shard tüketimi; tüm crafting hook'ları kaldırılır. API: `tools.loot_crafting_backend.reset_craft()`.

## Kampanya ve waypoint

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `progress_read` — Görev / waypoint kataloğu | `progressread` | — | — | Okuma |
| `mastery_choose` — Choose Mastery | `masteryopen {save_id}` | — | — | Görünüm |
| `campaign_complete` — Ana + yan kampanyayı tamamla | `questscomplete {save_id} {level_mode}` | level_mode: raise/keep | — | Oyun kaydı |
| `waypoints_unlock` — Tüm gerçek waypointleri aç | `waypointsunlock {save_id}` | — | — | Oyun kaydı |
| `character_level` — Set character level | `setlevel {save_id} {level}` | level: 2…100 | — | Oyun kaydı |

- **Görev / waypoint kataloğu:** Yüklü id, seviye/XP/ödüller, eligibility ve gerçek waypoint sahneleri. API: `tools.progression_backend.read()`.
- **Choose Mastery:** Open the game's first mastery selection screen after the mastery quest is completed. Choose and confirm in the game. Existing masteries, passive allocations and rewards are unchanged by opening the screen. API: `tools.progression_backend.open_mastery(save_id)`.
- **Ana + yan kampanyayı tamamla:** Henüz bitmemiş eligible kampanya görevleri ve normal ödülleri; level_mode raise: en az seviye 55, keep: görev XP'si yok, seviye aynı kalır; End of Time, MonolithHub, M_Rest waypointleri. Tekrar ödül vermez. API: `tools.progression_backend.apply("questscomplete", save_id, level_mode)`.
- **Tüm gerçek waypointleri aç:** Gerçek waypoint sahnelerini açar; Monolith timeline difficulty unlock ayrı işlemdir. API: `tools.progression_backend.apply("waypointsunlock", save_id)`.
- **Set character level:** Raise the loaded character to a level from 2 to 100 with the game's own level-ups: the passive and attribute points of each level come with them. A lower level is not offered. Creates a recovery backup. API: `tools.progression_backend.set_level(save_id, level)`.

## Monolith / endgame

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `build_blessingoptions` — Blessing choices | `buildset blessingoptions {value}` | value: 0/3/4/5 | 0 | Oturum |
| `build_blessingrolls` — Maximum blessing rolls | `buildset blessingrolls {value}` | value: 0…1 | 0 | Oturum |
| `echo_read` — Monolith Navigator | `echoread {save_id} {timeline} {difficulty}` | timeline: 1…254; difficulty: normal/empowered | — | Okuma |
| `echo_focus` — Show Echo in game | `echofocus {save_id} {timeline} {difficulty} {index}` | timeline: 1…254; difficulty: normal/empowered; index: 0…2147483647 | — | Görünüm |
| `monolith_read` — Monolith kataloğu / güncel run | `monolithread` | — | — | Okuma |
| `monolith_unlock` — Normal + Empowered timeline'ları aç | `monolithunlock {save_id}` | — | — | Oyun kaydı |
| `monolith_select` — Timeline / difficulty seç | `monolithselect {save_id} {timeline} {difficulty}` | timeline: 1…254; difficulty: normal/empowered | — | Oyun kaydı |
| `corruption` — Corruption | `corruption {save_id} {timeline} {difficulty} {value}` | timeline: 1…254; difficulty: normal/empowered; value: 0…65535 (runtime sınırı) | — | Oyun kaydı |
| `stability` — Stability | `stability {save_id} {timeline} {difficulty} {value}` | timeline: 1…254; difficulty: normal/empowered; value: 0…2147483647 (runtime sınırı) | — | Oyun kaydı |
| `stability_multiplier` — Stability kazanım çarpanı | `stabilitymult {value}` | value: 1…100 | 1 | Oturum |
| `monolith_noblessing` — No blessing choice | `noblessing {value}` | value: 0…1 | 0 | Oturum |
| `monolith_bossdoors` — Boss doors and Boss Rush | `bossdoors {value}` | value: 0…1 | 0 | Oturum |
| `monolith_questskip` — Boss'tan önceki görev echo'larını atla | `questskip {value}` | value: 0…1 | 0 | Oturum |

- **Blessing choices:** Choose Normal, 3, 4 or 5 options for newly generated Monolith boss rewards. This does not change existing rewards. Reset: `buildset blessingoptions 0`.
- **Maximum blessing rolls:** Use the upper roll limit on newly generated boss blessing options. Existing blessings are kept. Reset: `buildset blessingrolls 0`.
- **Monolith Navigator:** Search rewards on an existing Echo web. This does not generate new Echoes. API: `tools.monolith_backend.echoes(save_id, timeline, empowered)`.
- **Show Echo in game:** Focus a visible Echo in the normal game map. Does not start or complete it. API: `tools.monolith_backend.focus_echo(save_id, timeline, empowered, index)`.
- **Monolith kataloğu / güncel run:** 10 timeline / 20 difficulty; sınırlar, unlock/run, editable ve seçim. API: `tools.monolith_backend.read()`.
- **Normal + Empowered timeline'ları aç:** Tüm normal/Empowered unlock; mevcutları atlar. API: `tools.monolith_backend.unlock(save_id)`.
- **Timeline / difficulty seç:** Normal panel seçimi; echo başlatmaz/teleport etmez. Python empowered parametresi bool. API: `tools.monolith_backend.select(save_id, timeline, empowered)`.
- **Corruption:** Seçili run/difficulty için mutlak değer; UI sınırlarını runtime asset'ten al. Python empowered bool. API: `tools.monolith_backend.corruption(save_id, timeline, empowered, value)`.
- **Stability:** Seçili run/difficulty için mutlak değer; UI sınırlarını runtime asset'ten al. Python empowered bool. API: `tools.monolith_backend.stability(save_id, timeline, empowered, value)`.
- **Stability kazanım çarpanı:** Pozitif doğal kazanç; kayıpları/elle mutlak değer ayarını çarpmaz. API: `tools.monolith_backend.multiplier(value)`. Reset: `stabilitymult 1`.
- **No blessing choice:** The blessing choice does not open after a timeline boss, on every boss while this is on. You get no new blessing from those kills; the blessings you have stay. Drops and the way out are as usual. API: `tools.monolith_backend.no_blessing(value)`. Reset: `noblessing 0`.
- **Boss doors and Boss Rush:** A rock next to the waypoint in the Monolith Hub takes you to the Boss Hall. Ten doors there start a timeline's boss straight away, even a locked one. One switches Normal, Empowered (with your corruption) and Empowered with its Harbinger. One runs all ten in turn: the portal that opens after a kill starts the next boss, a town portal only takes you to town, and the same door goes on later. Bosses drop as usual. Go to the Monolith Hub from the map. API: `tools.monolith_backend.boss_doors(value)`. Reset: `bossdoors 0`.
- **Boss'tan önceki görev echo'larını atla:** Normal timeline'da Stability dolunca boss'tan önceki görev echo'ları tamamlanmış sayılır (MonolithRun.questCompletion boss'un sırasına); açılırken dolu run'lara EoT/Hub/Rest'te yedekle hemen uygulanır. API: `tools.monolith_backend.quest_skip(value)`. Reset: `questskip 0`.

## Circle of Fortune

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `cof_read` — CoF kataloğu / güncel durum | `cofread` | — | — | Okuma |
| `cof_join` — CoF'ye katıl | `cofjoin {save_id}` | — | — | Oyun kaydı |
| `cof_rank` — CoF rank | `cofrank {save_id} {value}` | value: 1…12 | — | Oyun kaydı |
| `cof_favor` — Favor bakiyesi | `coffavor {save_id} {value}` | value: 0…999999 | — | Oyun kaydı |
| `cof_reputation_grant` — Reputation EKLE | `cofreputation {save_id} {value}` | value: 0…1000000 | 0 | Oyun kaydı |
| `cof_lenses_unlock` — Rank'ın izin verdiği lensleri aç | `coflenses {save_id}` | — | — | Oyun kaydı |
| `cofpreview` — Prophecy değişikliğini önizle | `cofpreview {save_id} {slot} {reward} {lens}` | slot: 0…3; reward: 0…65535/none; lens: 0…11/none | — | Okuma |
| `cofprophecy` — Prophecy ödül / lens seç | `cofprophecy {save_id} {slot} {reward} {lens}` | slot: 0…3; reward: 0…65535/none; lens: 0…11/none | — | Oyun kaydı |
| `cof_charges` — Tamamlanmış prophecy şarjları | `cofcharges {save_id} {slot} {value}` | slot: 0…3; value: 0…99 | — | Oyun kaydı |
| `cof_favor_multiplier` — Favor kazanım çarpanı | `coffavormult {value}` | value: 1…100 | 1 | Oturum |
| `cof_reputation_multiplier` — Reputation kazanım çarpanı | `cofrepmult {value}` | value: 1…100 | 1 | Oturum |
| `cof_charge_multiplier` — Prophecy şarj hızı | `cofchargemult {value}` | value: 0…100 | 1 | Oturum |
| `cof_reward_multiplier` — Prophecy ödül adedi | `cofrewardmult {value}` | value: 1…25 | 1 | Oturum |
| `cof_spend_charges` — Prophecy başına harcanan şarj | `cofspend {value}` | value: 0…100 | 0 | Oturum |
| `cof_exalted_multiplier` — Exalted roll katsayısı | `cofexaltedmult {value}` | value: 1…100 | 1 | Oturum |
| `cof_t7_multiplier` — T7 roll katsayısı | `coft7mult {value}` | value: 1…100 | 1 | Oturum |
| `cof_lp_multiplier` — Unique LP roll katsayısı | `coflpmult {value}` | value: 1…100 | 1 | Oturum |
| `cof_double_enemy` — Düşman çift eşya ihtimali (%) | `cofdouble enemy {value}` | value: 0…100/reset | normal rank | Oturum |
| `cof_double_echo` — Normal Monolith çift eşya ihtimali (%) | `cofdouble echo {value}` | value: 0…100/reset | normal rank | Oturum |
| `cof_lens_celerity` — Celerity lens gücü | `coflensmult celerity {value}` | value: 1…100 | 1 | Oturum |
| `cof_lens_charity` — Charity lens gücü | `coflensmult charity {value}` | value: 1…100 | 1 | Oturum |
| `cof_lens_duplication` — Duplication lens gücü | `coflensmult duplication {value}` | value: 1…100 | 1 | Oturum |

- **CoF kataloğu / güncel durum:** Rank/Favor/Reputation/yuvalar/lensler/ödül uygunluğu ve tuning telemetrisi. API: `tools.cof_backend.read()`.
- **CoF'ye katıl:** MG'den geçiş ayrı açık seçim: cofjoin {save_id} switch; mevcut üyelik bırakılır. API: `tools.cof_backend.join(save_id, switch_from_merchant=False)`.
- **CoF rank:** Rank azaltma yuva/bonusları kapatabilir; rank içi Reputation sıfırlanır. API: `tools.cof_backend.rank(save_id, value)`.
- **Favor bakiyesi:** Mutlak bakiye; prophecy/Rep kazancı üretmez. API: `tools.cof_backend.favor(save_id, value)`.
- **Reputation EKLE:** Eklenecek miktar; mutlak bakiye ayarı değildir; gain çarpanını bypass eder. API: `tools.cof_backend.reputation(save_id, value)`.
- **Rank'ın izin verdiği lensleri aç:** Henüz alınmamış uygun lensleri normal satın alma yoluyla açar. API: `tools.cof_backend.unlock_lenses(save_id)`.
- **Prophecy değişikliğini önizle:** none seçimi kaldırır. Ödül değişince şarj sıfırlanır; lens değişikliğini önizle. Aynı ödül/lens iki yuvada olamaz. API: `tools.cof_backend.prophecy(save_id, slot, reward_id, lens_id, preview=True)`.
- **Prophecy ödül / lens seç:** none seçimi kaldırır. Ödül değişince şarj sıfırlanır; lens değişikliğini önizle. Aynı ödül/lens iki yuvada olamaz. API: `tools.cof_backend.prophecy(save_id, slot, reward_id, lens_id, preview=False)`.
- **Tamamlanmış prophecy şarjları:** 0–99 şarj; hemen eşya üretmez. Azaltma kesirli ilerlemeyi de sıfırlar. API: `tools.cof_backend.charges(save_id, slot, value)`.
- **Favor kazanım çarpanı:** Normal pozitif Favor; doğal türetilen Reputation ve prophecy akışı devam eder. API: `tools.cof_backend.favor_multiplier(value)`. Reset: `coffavormult 1`.
- **Reputation kazanım çarpanı:** Favor kazanım/harcamasından gelen Rep; elle ekleme hariç. Favor kazancında iki çarpan birleşir. API: `tools.cof_backend.reputation_multiplier(value)`. Reset: `cofrepmult 1`.
- **Prophecy şarj hızı:** Kehanetlerin, kazandığınız Favor'dan ne hızla dolduğu; deneyim ve Favor çarpanları bunu artık hızlandırmaz. 1 oyunun kendi hızı, 0 durdurur, en fazla 100. Favor/Rep bakiyesini değiştirmez; Tyranny harcama maliyetini artırmaz. API: `tools.cof_backend.charge_multiplier(value)`. Reset: `cofchargemult 1`.
- **Prophecy ödül adedi:** Normal spawn başına temel adet üst sınırı 250; rank12/Duplication birleşir; ek şarj tüketmez. API: `tools.cof_backend.reward_multiplier(value)`. Reset: `cofrewardmult 1`.
- **Prophecy başına harcanan şarj:** Kehanet tetiklenince oyun birikmiş şarja göre 1-6 şarj harcar (3'ten 3, 11'den 4, 20'den 5, 30'dan 6) ve harcanan her şarj için ödülünü bir kez verir. 0 oyunun kendisi; n en fazla n şarj harcar (oyununkinden az değil); 100 hepsini harcar. Fazla şarjlar oyunun kendi ödül çağrısıyla harcanır, ödül adedi çarpanı onlara da uygulanır. API: `tools.cof_backend.spend_charges(value)`. Reset: `cofspend 0`.
- **Exalted roll katsayısı:** Native coefficient × ayar (rank12: 1.5); Rare→Exalted gerçek şansına da uygulanır. Yüzde değildir. API: `tools.cof_backend.exalted_multiplier(value)`. Reset: `cofexaltedmult 1`.
- **T7 roll katsayısı:** Native coefficient × ayar (rank12: 2); seviye/tier uygunluğu oyunda kalır. Yüzde değildir. API: `tools.cof_backend.t7_multiplier(value)`. Reset: `coft7mult 1`.
- **Unique LP roll katsayısı:** Yalnız native CoF bonusuna uygun Unique. LP 0–4; Weaver's Will istisnası; garanti LP adedi değildir. API: `tools.cof_backend.lp_multiplier(value)`. Reset: `coflpmult 1`.
- **Düşman çift eşya ihtimali (%):** Ayar doğrudan yüzde; 0 etkisiz çift şans, reset normal rank bonusu. Echo: eşya ödülü, Tomb/Gold/XP istisnaları normal. API: `tools.cof_backend.double_drop_chance("enemy", percent_or_None)`. Reset: `cofdouble enemy reset`.
- **Normal Monolith çift eşya ihtimali (%):** Ayar doğrudan yüzde; 0 etkisiz çift şans, reset normal rank bonusu. Echo: eşya ödülü, Tomb/Gold/XP istisnaları normal. API: `tools.cof_backend.double_drop_chance("echo", percent_or_None)`. Reset: `cofdouble echo reset`.
- **Celerity lens gücü:** +%50 ekstra şarj katkısını ölçekler: x3 → +%150 (toplam x2.5). API: `tools.cof_backend.lens_multiplier("celerity", value)`. Reset: `coflensmult celerity 1`.
- **Charity lens gücü:** Diğer yuvaya +%10 ekstra şarj katkısı: x5 → +%50. API: `tools.cof_backend.lens_multiplier("charity", value)`. Reset: `coflensmult charity 1`.
- **Duplication lens gücü:** %40 ek ödül şansını ölçekler; %100'e sınırlandırılır. API: `tools.cof_backend.lens_multiplier("duplication", value)`. Reset: `coflensmult duplication 1`.

## Faction / Weaver bilgileri

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `factions_read` — CoF / MG / Knights / Weaver bilgileri | `factionread` | — | — | Okuma |

- **CoF / MG / Knights / Weaver bilgileri:** Dört faction'ın rank asset'leri/durumları; Weaver earned points ve 13+40=53 sınırı. MG/Weaver mutation API hazır değil. API: `tools.progression_backend.request("factionread")`.

## Bağlantı ve karakter

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `report_read` — In-game report | `reportread` | — | — | Okuma |
| `report_key` — In-game report hotkey | `reportkey {key}` | key: F5/F6/F7/F8/F9/F10/F11/F12/off | F8 | Görünüm |
| `report_now` — Create in-game report now | `reportnow` | — | — | Görünüm |
| `session_read` — Bağlantı / geçiş durumu | `sessionread` | — | — | Okuma |
| `status` — Tüm mod ayarları / sayaçlar | `status` | — | — | Okuma |
| `player_read` — Yüklü karakter kimliği | `playerread` | — | — | Okuma |
| `characters` — Çevrimdışı karakterler | `characters` | — | — | Okuma |
| `play_offline` — Play Offline | `playoffline` | — | — | Görünüm |
| `load_character` — Çevrimdışı karakter yükle | `loadname {name} {level}` | level: 1…100 | — | Görünüm |

- **In-game report:** Read the in-game report hotkey and the reports folder.
- **In-game report hotkey:** Key that saves a report while the game window is in front: screenshot, game and EpochPact state and recent logs in <game>/EpochPact/reports. Remembered by the mod; off disables it.
- **Create in-game report now:** Save the same report as the hotkey, from EpochPact.
- **Bağlantı / geçiş durumu:** InGame ve transitioning=false kontrolü.
- **Tüm mod ayarları / sayaçlar:** Offline gate, etkin çarpanlar ve hata/hook durumları.
- **Yüklü karakter kimliği:** İsim/seviye/IsOffline; save id için progressread kullan.
- **Çevrimdışı karakterler:** Normal karakter seçim paneli okunur.
- **Play Offline:** Normal Login paneli; geçiş bittikten sonra çalışır.
- **Çevrimdışı karakter yükle:** Normal seçim tile double-click; boşluksuz tam isim, isteğe bağlı seviye. Sonra yüklü id'yi tekrar oku.

## Yedek / geri alma

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `undo` — Son işlemin yedeğini geri yükle | Python API | — | — | Geri alma |

- **Son işlemin yedeğini geri yükle:** Snapshot ve yüklü karakteri doğrular, oyunu normal kapatır, geri yükler. UI kullanıcının seçtiği işleme bağlamalı. API: `tools.progression_backend.undo(Path(backup))`.

## Unique Atlas

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `atlas_read` — Unique Atlas | `atlasread` | — | — | Okuma |

- **Unique Atlas:** Read the game's Unique/Set catalog and the loaded stash, inventory and equipment. Wishlist stays local. API: `tools.collection_backend.atlas()`.

## Stash Assistant

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `stash_read` — Stash Assistant | `stashread` | — | — | Okuma |

- **Stash Assistant:** Compare owned equipment and duplicate uniques. Protection is a local reminder; no items are changed. API: `tools.collection_backend.stash()`.

## Skills & Trees

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `build_read` — Build settings | `buildread` | — | — | Okuma |
| `respec_skills` — Refund all skill points | `treerespec {save_id} skills` | — | — | Oyun kaydı |
| `respec_passives` — Refund all passive points | `treerespec {save_id} passives` | — | — | Oyun kaydı |
| `respec_weaver` — Refund all Weaver points | `treerespec {save_id} weaver` | — | — | Oyun kaydı |
| `build_skillxp` — Skill XP multiplier | `buildset skillxp {value}` | value: 1…100 | 1 | Oturum |
| `build_passivepoints` — Passive points multiplier | `buildset passivepoints {value}` | value: 1…10 | 1 | Oturum |
| `build_skillpoints` — Skill points multiplier | `buildset skillpoints {value}` | value: 1…10 | 1 | Oturum |
| `build_weaverpoints` — Weaver points multiplier | `buildset weaverpoints {value}` | value: 1…10 | 1 | Oturum |
| `build_weaverflat` — Extra Weaver points | `buildset weaverflat {value}` | value: 0…500 | 0 | Oturum |
| `build_skillnodes` — Ignore skill node connections | `buildset skillnodes {value}` | value: 0…1 | 0 | Oturum |
| `build_passivenodes` — Ignore passive connections and mastery gates | `buildset passivenodes {value}` | value: 0…1 | 0 | Oturum |
| `build_weavernodes` — Ignore Weaver node connections | `buildset weavernodes {value}` | value: 0…1 | 0 | Oturum |
| `build_masteryskills` — Skills of your other masteries | `buildset masteryskills {value}` | value: 0…1 | 0 | Oturum |
| `build_projectiles` — Projectile count multiplier | `buildset projectiles {value}` | value: 1…8 | 1 | Oturum |
| `build_projectileflat` — Extra projectiles | `buildset projectileflat {value}` | value: 0…32 | 0 | Oturum |

- **Build settings:** Read current skill, passive and Weaver budgets and build settings.
- **Refund all skill points:** Refund all specialised skill tree allocations without losing skill levels or XP. Skill specialisations and gear levels are kept.
- **Refund all passive points:** Refund all passive allocations for free. Class, mastery choice and earned points are kept. Skills unlocked only by those allocations may be unequipped, as in a normal respec.
- **Refund all Weaver points:** Refund all Weaver tree allocations without spending Memory Amber. Weaver rank and earned points are kept.
- **Skill XP multiplier:** Multiply positive specialised skill XP gains. Character level XP is unchanged by this control. Reset: `buildset skillxp 1`.
- **Passive points multiplier:** Multiply points earned from levels; quest points stay unchanged. Fractional totals are rounded down, so 1.5× grants three points across two eligible levels. Reset: `buildset passivepoints 1`.
- **Skill points multiplier:** Multiply the skill's total point budget, including gear skill levels. Level 20 plus one gear level at 2× provides 42 points. Reset: `buildset skillpoints 1`.
- **Weaver points multiplier:** Multiply earned Weaver points from rank and Woven Echo progress. Reset: `buildset weaverpoints 1`.
- **Extra Weaver points:** Add a fixed number of Weaver points after applying the multiplier. Reset: `buildset weaverflat 0`.
- **Ignore skill node connections:** Allow allocation without the preceding skill nodes. Point budgets and individual node caps still apply. Reset: `buildset skillnodes 0`.
- **Ignore passive connections and mastery gates:** Allocate passive nodes without their preceding connections or mastery thresholds. Actual mastery totals, point budgets and node caps are kept. Reset: `buildset passivenodes 0`.
- **Ignore Weaver node connections:** Allow allocation without preceding Weaver nodes. Point budgets and node caps still apply. Reset: `buildset weavernodes 0`.
- **Skills of your other masteries:** The skills of your class's other masteries unlock as they do for your own mastery: with the points you put in their passive tree (for a Forge Guard, Paladin's Judgement at 30 and Symbols of Hope at 35 Paladin points). The skill each mastery gives when it is chosen (such as Holy Aura) stays with it. Switched off, those skills leave your skill bar. Reset: `buildset masteryskills 0`.
- **Projectile count multiplier:** Multiply player-owned projectile volleys and moving projectile emissions that lack a native extra-projectile component. Each emission group is capped at 64. Beams, stationary areas, summons and enemy attacks are excluded. Reset: `buildset projectiles 1`.
- **Extra projectiles:** Add extra projectiles after the multiplier in each projectile emission group. Supports native volleys and retrofitted moving projectiles; does not duplicate beams or stationary areas. Reset: `buildset projectileflat 0`.

## Equipment

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `build_offhand` — Unrestricted offhand equipment | `buildset offhand {value}` | value: 0…1 | 0 | Oturum |
| `build_fullsets` — Full set bonuses from one piece | `buildset fullsets {value}` | value: 0…1 | 0 | Oturum |
| `build_primordials` — Wear any number of primordial items | `buildset primordials {value}` | value: 0…1 | 0 | Oturum |
| `build_anylevel` — Wear gear above your level | `buildset anylevel {value}` | value: 0…1 | 0 | Oturum |
| `transmog_read` — Item looks | `transmogread` | — | — | Okuma |
| `transmog_mirror` — Character mirror | `transmogshot {yaw}` | yaw: -360…360 | — | Okuma |
| `transmog_set` — Change an item's look | `transmog {slot} {look}` | slot: helmet/body/gloves/boots/belt/weapon/offhand/all; look: single_token | — | Yüklü aktör |
| `build_zerrickbody` — Rogue look: Zerrick | `buildset zerrickbody {value}` | value: 0…1 | 0 | Görünüm |

- **Unrestricted offhand equipment:** Allow weapons in the offhand and remove linked two-handed equipment conflicts. Normal level and class requirements still apply. Reset: `buildset offhand 0`.
- **Full set bonuses from one piece:** Activate the missing bonuses of each equipped set. Removing its last piece removes the bonuses. Reset: `buildset fullsets 0`.
- **Wear any number of primordial items:** Wear more than one primordial item (Primordial Unique or Exalted) and get the bonuses of all of them. Switched off, the game's limit of one returns: while you wear more, their bonuses stop until you take the extra items off. Reset: `buildset primordials 0`.
- **Wear gear above your level:** Equip items whose level requirement is above your character's level. Class, faction and the other requirements stay. Switched off, what you already wear stays on; new items need the level again. Reset: `buildset anylevel 0`.
- **Item looks:** Read the looks of the equipped items: each visible slot's item, the look it shows and the looks that fit.
- **Character mirror:** A picture of the loaded character, from the front or turned, with the looks it wears.
- **Change an item's look:** Make an equipped item look like another item of the same type: any base item or Unique of that type, with the game's own art. The look stays when you change zone or equip another item of that type, until you set it back to the item's own look. Shop cosmetics are not touched. Remembered per character by EpochPact. Slot all with none takes every look off.
- **Rogue look: Zerrick:** This Rogue wears the body of Zerrick, the campaign's male rogue, and speaks with a man's voice: his own combat lines, and the Sentinel's for what he never says (no mana, cannot equip, bags full). In play and on the character screen; each Rogue keeps its own choice, and the creation screen shows the game's Rogue. Display only: your items, stats and saves do not change. Your weapons stay in his hands; armour looks do not show on him. Reset: `buildset zerrickbody 0`.

## Summons

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `build_summonduration` — Summon lifetime multiplier | `buildset summonduration {value}` | value: 1…10 | 1 | Oturum |
| `build_minionextra` — Extra minions and companions per skill | `buildset minionextra {value}` | value: 0…20 | 0 | Oturum |
| `build_totemextra` — Extra totems per skill | `buildset totemextra {value}` | value: 0…10 | 0 | Oturum |
| `build_ballistaextra` — Extra ballistas | `buildset ballistaextra {value}` | value: 0…10 | 0 | Oturum |
| `build_forgedextra` — Extra forged weapons | `buildset forgedextra {value}` | value: 0…20 | 0 | Oturum |
| `build_companionextra` — Extra companions | `buildset companionextra {value}` | value: 0…10 | 0 | Oturum |
| `build_immortalminions` — Immortal minions | `buildset immortalminions {value}` | value: 0…1 | 0 | Oturum |
| `build_minionsnap` — Minions without acceleration | `buildset minionsnap {value}` | value: 0…1 | 0 | Oturum |
| `damage_session_read` — Damage session | `damagesession` | — | — | Okuma |
| `damage_session` — Damage session control | `damagesession {action}` | action: start/stop/reset | — | Görünüm |
| `damage_icon` — Damage window icon | `damageicon {key}` | key: single_token | — | Okuma |
| `death_recap_read` — Death recap | `deathrecap` | — | — | Okuma |
| `death_recap` — Record deaths | `deathrecap {value}` | value: 0…1 | 1 | Oturum |
| `death_recap_clear` — Clear the death recap | `deathrecap clear` | — | — | Görünüm |
| `summons_read` — Live summoned allies | `summonread` | — | — | Okuma |

- **Summon lifetime multiplier:** Extend player-owned summon expiry timers and slow native health decay, including Wraith/Abomination paths. AI, attacks and combat damage remain normal. Permanent minions remain permanent. Reset: `buildset summonduration 1`.
- **Extra minions and companions per skill:** Raise each summon skill's own limit by this many: skeletons, skeletal mages, wraiths, golems, zombies, other minions and companions, for example three Bears. Your companion limit rises with it. Cast the skill again to fill the new places. Totems, ballistas and forged weapons have their own settings. Reset: `buildset minionextra 0`.
- **Extra totems per skill:** Raise each totem skill's own limit by this many (Thorn Totem, Storm Totem, Warcry Totem and other totems). Reset: `buildset totemextra 0`.
- **Extra ballistas:** Raise the Ballista limit by this many. Reset: `buildset ballistaextra 0`.
- **Extra forged weapons:** Raise the forged weapon limit by this many. Reset: `buildset forgedextra 0`.
- **Extra companions:** Raise your companion limit by this many, for more kinds at once. For more of the same companion use Extra minions and companions per skill. Reset: `buildset companionextra 0`.
- **Immortal minions:** Your minions, companions, totems and ballistas cannot be killed by damage (the game's own cannot-die state): lethal damage leaves them at 0 health. They still end when their duration runs out or when they are unsummoned. Switching it off gives a minion at 0 health 1 health back. Reset: `buildset immortalminions 0`.
- **Minions without acceleration:** Your minions, companions and other summons reach their full speed at once and stop at once, turning at once too, instead of speeding up and sliding to a stop. Fast minions then stay on their targets instead of running past them. The game's own values come back when it is off. Reset: `buildset minionsnap 0`.
- **Damage session:** Read the damage session: per ally type and your character, DPS over 10 s, 60 s, 10 min and 60 min, averages, totals and hits.
- **Damage session control:** Start, stop or reset the damage session. Damage is only recorded while it runs; stopped values stay until reset.
- **Damage window icon:** The game's own skill or class icon for one damage window source, as a small PNG. Reading it does not change the game.
- **Death recap:** The last deaths since the game started: the hits of the 10 seconds before each (attacker, skill or ailment, damage by type, health and ward after) and the buffs and debuffs shown at the death. Reading it does not change the game.
- **Record deaths:** Keep the hits your character takes so the death recap can show the 10 seconds before each death. On by default; the hits are only kept in memory until the game closes. Reset: `deathrecap 1`.
- **Clear the death recap:** Forget the recorded deaths. The game is unchanged.
- **Live summoned allies:** Read each active player-owned summon: health, armour, uncapped resistances and global damage increase. These are actual live values; damage increase is not skill DPS.

## Display & Camera

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `build_zoom` — Camera distance | `buildset zoom {value}` | value: 1…2 | 1 | Oturum |
| `build_cameraangle` — Camera angle | `buildset cameraangle {value}` | value: 0…85 | 0 | Oturum |
| `qol_shadows` — Disable shadows | `qolset shadows {value}` | value: 0…1 | 0 | Oturum |
| `qol_reflections` — Disable reflections | `qolset reflections {value}` | value: 0…1 | 0 | Oturum |
| `qol_bloom` — Disable bloom | `qolset bloom {value}` | value: 0…1 | 0 | Oturum |
| `qol_motionblur` — Disable motion blur | `qolset motionblur {value}` | value: 0…1 | 0 | Oturum |
| `qol_occlusion` — Disable ambient occlusion | `qolset occlusion {value}` | value: 0…1 | 0 | Oturum |
| `qol_fog` — Disable volumetric fog | `qolset fog {value}` | value: 0…1 | 0 | Oturum |
| `map_minimapsize` — Minimap size | `mapset minimapsize {value}` | value: 0.5…2.5 | 1 | Oturum |
| `map_minimapzoom` — Minimap zoom | `mapset minimapzoom {value}` | value: 0.25…4 | 1 | Oturum |
| `map_minimapopacity` — Minimap opacity | `mapset minimapopacity {value}` | value: 0…1 | 0 | Oturum |
| `map_hideoutbutton` — Hideout button under the minimap | `mapset hideoutbutton {value}` | value: 0…1 | 1 | Oturum |
| `tier_icons` — Affix tiers on item icons | `tierset icons {value}` | value: 0…1 | 0 | Oturum |
| `tier_tooltips` — Tier tags in tooltips | `tierset tooltips {value}` | value: 0…1 | 0 | Oturum |
| `tier_lines` — Colour affix lines by tier | `tierset lines {value}` | value: 0…1 | 0 | Oturum |
| `tier_rules` — Loot filter rule in tooltips | `tierset rules {value}` | value: 0…1 | 0 | Oturum |
| `tier_rule_position` — Rule line position | `tierset rulepos {value}` | value: 0/1/2 | 0 | Oturum |
| `tier_rule_parts` — Rule line shows | `tierset ruleparts {value}` | value: 15/14/10/12/8/6/2 | 15 | Oturum |
| `tier_special` — Mark Personal, Champion and Experimental affixes | `tierset special {value}` | value: 0…1 | 1 | Oturum |
| `tier_color` — Tier colour | `tiercolor {tier} {color}` | tier: 1…8; color: single_token | — | Oturum |
| `tier_rule_color` — Rule line colour | `tiercolor rule {color}` | color: single_token | — | Oturum |
| `tier_read` — Tier display status | `tierread` | — | — | Okuma |
| `map_settings_read` — Map display settings | `mapsettings` | — | — | Okuma |
| `font_family` — Interface font | `fontset family {family}` | family: single_token | game | Oturum |
| `font_scale` — Interface text size | `fontset scale {value}` | value: 0.7…1.5 | 1 | Oturum |
| `font_case` — Letter case as written | `fontset case {value}` | value: 0…1 | 0 | Oturum |
| `font_read` — Font status | `fontread` | — | — | Okuma |
| `effects_enabled` — In-game effect HUD | `effectsset enabled {value}` | value: 0…1 | 0 | Oturum |
| `effects_player` — Show effects on you | `effectsset player {value}` | value: 0…1 | 1 | Oturum |
| `effects_target` — Show target effects | `effectsset target {value}` | value: 0…1 | 1 | Oturum |
| `effects_descriptions` — Show effect descriptions | `effectsset descriptions {value}` | value: 0…1 | 1 | Oturum |
| `effects_scale` — Effect HUD size | `effectsset scale {value}` | value: 0.7…1.5 | 1 | Oturum |
| `effects_rows` — Maximum visible effect rows | `effectsset rows {value}` | value: 1…12 | 5 | Oturum |
| `effects_read` — Effect HUD status | `effectsread` | — | — | Okuma |

- **Camera distance:** Move the overhead camera farther away. This changes distance, not field of view; 1× restores the normal distance. Reset: `buildset zoom 1`.
- **Camera angle:** Set the overhead camera pitch in degrees. Zero uses the game's normal angle. Your saved camera preferences are kept. Reset: `buildset cameraangle 0`.
- **Disable shadows:** Disable rendered shadows for this session. Your saved graphics settings are kept. Reset: `qolset shadows 0`.
- **Disable reflections:** Disable real-time reflection probes and screen-space reflection effects. Existing graphics preferences are restored when disabled. Reset: `qolset reflections 0`.
- **Disable bloom:** Disable bloom in active scene post-processing profiles, without changing saved graphics preferences. Reset: `qolset bloom 0`.
- **Disable motion blur:** Disable motion blur in scene post-processing profiles. Reset: `qolset motionblur 0`.
- **Disable ambient occlusion:** Disable ambient occlusion in scene post-processing profiles. Reset: `qolset occlusion 0`.
- **Disable volumetric fog:** Disable the game's Hx volumetric camera effect for this session. Normal gameplay visibility and saved settings are kept. Reset: `qolset fog 0`.
- **Minimap size:** Scale the corner minimap, including its frame. 1 is the game's size. Reset: `mapset minimapsize 1`.
- **Minimap zoom:** Below 1 zooms the corner minimap in, above 1 shows more of the area. 1 is the game's zoom. Reset: `mapset minimapzoom 1`.
- **Minimap opacity:** Opacity of the corner minimap, its frame and icons. 0 keeps the game's own value. Reset: `mapset minimapopacity 0`.
- **Hideout button under the minimap:** The small house button under the minimap that takes you to your hideout. It hides by itself while your inventory or another game window is open. Off: it is never shown, and F6 > Hideout still takes you there. Reset: `mapset hideoutbutton 1`.
- **Affix tiers on item icons:** Show each affix tier as coloured digits on inventory, stash and equipment icons (for example 7 6 5 4). Display only; items are unchanged. Reset: `tierset icons 0`.
- **Tier tags in tooltips:** Add a coloured T1-T8 tag in front of each affix in item tooltips. The tags are removed when switched off. Reset: `tierset tooltips 0`.
- **Colour affix lines by tier:** Colour each affix line in item tooltips with its tier colour. The original text returns when switched off. Reset: `tierset lines 0`.
- **Loot filter rule in tooltips:** Show which loot filter rule matches an item in its tooltip: rule number, Show/Hide/Highlight and the rule name, in the colour the rule gives the item's label. Reset: `tierset rules 0`.
- **Rule line position:** Where the loot filter rule line appears in item tooltips: under the item type, before the affixes, or at the end of the tooltip. Reset: `tierset rulepos 0`.
- **Rule line shows:** What the loot filter rule line in item tooltips shows: the "Loot filter:" label, the rule number, Show, Hide or Highlight, and the rule name. For a rule without a name the game's own description is used, without its "Show All" or "Hide All" words. Reset: `tierset ruleparts 15`.
- **Mark Personal, Champion and Experimental affixes:** Put a small coloured square before Personal (sky blue), Champion (amber) and Experimental (orchid) affix lines in item tooltips, so they stand apart from regular affixes. Shown with the tier tags or tier colours. Reset: `tierset special 1`.
- **Tier colour:** Choose the colour for one affix tier (six hexadecimal digits, for example E0315A). Reset: `tiercolor reset`.
- **Rule line colour:** Colour of the loot filter rule line in item tooltips: the colour the item's label has on the ground (label), or one colour you choose (six hexadecimal digits, for example E0315A). Reset: `tiercolor rule label`.
- **Tier display status:** Read tier display settings, palette and counters.
- **Map display settings:** Read minimap and overlay display settings.
- **Interface font:** Use a Windows font for the game's interface text; game restores the original fonts. Characters the font lacks use the game's font. Reset: `fontset family game`.
- **Interface text size:** Multiply the size of the game's interface text. 1 is the game's size. Reset: `fontset scale 1`.
- **Letter case as written:** Show names and texts in the letter case they were written in: the game draws many texts in capitals, lower case or small capitals. With the game font lower-case letters still look like small capitals; choose a Windows font above for real lower-case letters. Undone when you switch it off or close EpochPact. Reset: `fontset case 0`.
- **Font status:** Read the font choice, Windows font families and counters.
- **In-game effect HUD:** Show live effect names, game icons, stack counts and available timers while playing. Click-through, offline and session only. Reset: `effectsset enabled 0`.
- **Show effects on you:** Show the buffs and debuffs exposed by the game's own player effect UI. Reset: `effectsset player 1`.
- **Show target effects:** Show the ailments exposed by the currently displayed target's native health bar. Changing target clears the previous effects. Reset: `effectsset target 1`.
- **Show effect descriptions:** Show a short description read from the game's effect definition. Unknown values are not estimated. Reset: `effectsset descriptions 1`.
- **Effect HUD size:** Scale the effect panels. Their row count is limited to the available screen space. Reset: `effectsset scale 1`.
- **Maximum visible effect rows:** Limit rows per panel; additional active effects are counted below the visible rows. This does not limit which game icons can appear. Reset: `effectsset rows 5`.
- **Effect HUD status:** Read effect HUD settings and availability without enabling it.

## World & Exploration

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `qol_read` — Convenience settings | `qolread` | — | — | Okuma |
| `qol_arearadius` — Interaction radius | `qolarea radius {value}` | value: 1…30 | 3 | Oturum |
| `qol_areashape` — Interaction area shape | `qolarea shape {value}` | value: 0/1 | 0 | Oturum |
| `qol_areashow` — Show interaction areas | `qolarea show {value}` | value: 0…1 | 0 | Oturum |
| `qol_areacolor` — Interaction area colour | `qolarea color {color}` | color: single_token | 3FD0FF | Oturum |
| `qol_chests` — Open nearby chests | `qolset chests {value}` | value: 0…1 | 0 | Oturum |
| `qol_shrines` — Activate nearby shrines | `qolset shrines {value}` | value: 0…1 | 0 | Oturum |
| `qol_portals` — Use the next nearby portal | `qolset portals {value}` | value: 0…1 | 0 | Oturum |
| `rage_read` — Rage of Morditas settings | `rageread` | — | — | Okuma |
| `rage_spawn` — Rage of Morditas chance | `rageset spawn {value}` | value: 1…5 | 1 | Oturum |
| `rage_hunttime` — Rage of Morditas hunt time | `rageset hunttime {value}` | value: 1…5 | 1 | Oturum |
| `rage_charges` — Kills for Bloodrage charges | `rageset charges {value}` | value: 0.2…1 | 1 | Oturum |
| `rage_buffs` — Kills for hunt buffs | `rageset buffs {value}` | value: 0.2…1 | 1 | Oturum |
| `rage_blood` — Blood forging potential share | `rageset blood {value}` | value: -1/0/25/50/75/100 | -1 | Oturum |
| `rage_lizards` — Loot Lizard chance | `rageset lizards {value}` | value: 0…20 | 1 | Oturum |
| `rage_nemesis` — Nemesis chance | `rageset nemesis {value}` | value: 0…20 | 1 | Oturum |
| `ailment_read` — Ailment settings | `ailmentread` | — | — | Okuma |
| `ailment_stacks` — Ailment stack cap | `ailmentset stacks {value}` | value: 1…30 | 1 | Oturum |
| `ailment_duration` — Ailment duration | `ailmentset duration {value}` | value: 1…10 | 1 | Oturum |
| `map_reveal` — Reveal zone map | `mapreveal {value}` | value: 0…1 | 0 | Oturum |
| `map_read` — Map display status | `mapread` | — | — | Okuma |

- **Convenience settings:** Read the current world and display controls.
- **Interaction radius:** How near a chest, shrine or portal must be before it is used: this many game units around it (3 is the earlier fixed distance). The height may differ by up to the same distance, at least 3, so objects on another floor stay out. Reset: `qolarea radius 3`.
- **Interaction area shape:** The area around each chest, shrine or portal: a circle, or a square. Reset: `qolarea shape 0`.
- **Show interaction areas:** Draw the area around each chest, shrine and portal that will still be used, within 60 game units. An outline disappears once the object is used. Reset: `qolarea show 0`.
- **Interaction area colour:** Colour of the drawn areas (six hexadecimal digits, for example 3FD0FF). Reset: `qolarea color 3FD0FF`.
- **Open nearby chests:** Open eligible world chests within the interaction radius, through the normal interaction. Locked and used chests are skipped. Reset: `qolset chests 0`.
- **Activate nearby shrines:** Activate eligible shrines within the interaction radius. Native conditions and the normal shrine buff are kept. Reset: `qolset shrines 0`.
- **Use the next nearby portal:** Arm a single automatic portal interaction within the interaction radius. Waits 10 seconds after loading and turns off after use to prevent travel loops. Reset: `qolset portals 0`.
- **Rage of Morditas settings:** Read the Rage of Morditas values the game uses now and its own ones: encounter chance, hunt time, kills for Bloodrage charges and hunt buffs, Blood forging potential share.
- **Rage of Morditas chance:** Multiplies the chance of a Rage of Morditas Blood Crystal in a zone. In each zone that can have one (many campaign zones and normal Monolith echoes) the game rolls 30 % times the zone's own factor, about 0.9 to 3.3; from 4 every such zone gets one. Reset: `rageset spawn 1`.
- **Rage of Morditas hunt time:** Multiplies the hunt's starting time (the game's 20–25 s) and the time each kill adds (0.5 / 2 / 3 s for normal, magic and rare monsters, 10 s for a champion). The game itself gives a kill less time the longer the hunt already is. Reset: `rageset hunttime 1`.
- **Kills for Bloodrage charges:** The share of hunt kills needed for each Bloodrage charge: the game's 20, 50, 90, 140 and 200 kills at 1; 0.5 halves them, 0.2 needs a fifth. There are still five charges. Reset: `rageset charges 1`.
- **Kills for hunt buffs:** The share of hunt kills needed for each random hunt buff: the game's 20, 50, 90 and 140 kills at 1. Reset: `rageset buffs 1`.
- **Blood forging potential share:** Every Rage of Morditas reward item gets Ice or Blood forging potential; this is how many get Blood. The game's own share is 50 %. The Rituals of Ice and Blood still give their own type. Reset: `rageset blood -1`.
- **Loot Lizard chance:** Multiplies how many Loot Lizards the game places in a zone; 0 places none. It applies from the next zone you enter. Reset: `rageset lizards 1`.
- **Nemesis chance:** Multiplies the chance of a Nemesis encounter in a zone; 0 places none. Your level must still reach the game's minimum. It applies from the next zone you enter. Reset: `rageset nemesis 1`.
- **Ailment settings:** Read every ailment's stack cap and base duration, the game's own and the ones used now. Reading it does not change the game.
- **Ailment stack cap:** Multiplies the most stacks of every ailment you and your minions apply that has a hard cap: Time Rot's 12 becomes 24 at 2 and 360 at 30. Ailments without a cap stay without one. Enemies' ailments keep the game's values. Reset: `ailmentset stacks 1`.
- **Ailment duration:** Multiplies the base duration of every ailment you and your minions apply, your buffs included: Time Rot's 3 seconds become 4.5 at 1.5 and 15 at 5. Your own increased duration still adds on top. Enemies' ailments keep the game's values. Reset: `ailmentset duration 1`.
- **Reveal zone map:** Display the whole minimap/overlay using a fog shader substitution. Does not change exploration saves or spawn enemies. Off restores the current native fog texture. API: `tools.loot_crafting_backend.reveal_map(value)`. Reset: `mapreveal 0`.
- **Map display status:** Read map visibility and active hooks. API: `tools.loot_crafting_backend.map_read()`.

## Inventory shortcuts

| Kontrol ID / adı | Komut | Aralık / seçenek | Başlangıç | Kalıcılık |
|---|---|---|---|---|
| `inventory_read` — Live inventory | `inventoryread` | — | — | Okuma |
| `inventory_stash` — Toggle stash | `inventoryaction {save_id} stash` | — | — | Görünüm |
| `inventory_vendor` — Toggle vendor | `inventoryaction {save_id} vendor` | — | — | Görünüm |
| `inventory_stashall` — Stash all inventory items | `inventoryaction {save_id} stashall` | — | — | Oyun kaydı |
| `inventory_eternity` — Open Eternity Cache | `eternitycache {save_id}` | — | — | Görünüm |
| `inventory_sellall` — Sell all inventory items | `inventoryaction {save_id} sellall` | — | — | Oyun kaydı |
| `inventory_tools_read` — Sorting and selling settings | `invread` | — | — | Okuma |
| `inventory_autosort` — Sort the inventory automatically | `invset autosort {value}` | value: 0…1 | 0 | Oturum |
| `inventory_autosortall` — Sort every stash tab automatically | `invset autosortall {value}` | value: 0…1 | 0 | Oturum |
| `inventory_sellkeep` — Sell all keeps | `invset sellkeep {value}` | value: 0/1/2 | 1 | Oturum |
| `inventory_pages` — Inventory and idol pages | `invset pages {value}` | value: 0…1 | 1 | Oturum |
| `inventory_idolsall` — Every idol page counts | `invset idolsall {value}` | value: 0…1 | 1 | Oturum |
| `inventory_idolslots` — All idol slots open | `invset idolslots {value}` | value: 0…1 | 0 | Oturum |
| `inventory_pagesstash` — Move waiting pages to the stash | `itempages tostash` | — | — | Oyun kaydı |
| `inventory_sorttab` — Sort a stash tab automatically | `invsorttab {tab} {value}` | tab: 0…999999; value: 0…1 | — | Oturum |
| `stash_rules_read` — Stash tabs from loot filter | `stashrules {save_id}` | — | — | Okuma |
| `stash_rules_create` — Create tabs from loot filter | `stashrulescreate {save_id} {hidden} {disabled}` | hidden: 0…1; disabled: 0…1 | — | Oyun kaydı |
| `stash_rule_assign` — Link a tab to a rule | `stashruleassign {save_id} {tab} {rule}` | tab: 0…1000000; rule: 0…10000 | — | Oyun kaydı |
| `stash_rules_sort` — Sort inventory by filter rule | `stashrulesort {save_id}` | — | — | Oyun kaydı |

- **Live inventory:** Read the loaded character and inventory item count without changing items.
- **Toggle stash:** Use the game's normal inventory interface and transactions. Stash all creates a recovery backup and leaves items that cannot be moved in your inventory.
- **Toggle vendor:** Use the game's normal inventory interface and transactions. Stash all creates a recovery backup and leaves items that cannot be moved in your inventory.
- **Stash all inventory items:** Use the game's normal inventory interface and transactions. Stash all creates a recovery backup and leaves items that cannot be moved in your inventory.
- **Open Eternity Cache:** Open the game's own Eternity Cache wherever you are, without running the Temporal Sanctum: put in a Unique with Legendary Potential and an Exalted item, choose the affixes to keep (one choice per Legendary Potential; with 4 all go over) and Seal; the game makes the legendary. Works as a Tier 4 cache (Uniques of any level) and as often as you like. With a legendary waiting in the cache, it opens the cache to take it out.
- **Sell all inventory items:** Sell every inventory item the vendor buys, with the game's own sale (as Ctrl+click on an item). The vendor opens first when it is not open. What Sell all keeps is chosen below; equipped items are never sold. Sold items are in the vendor's buyback list. Creates a recovery backup.
- **Sorting and selling settings:** Read the automatic sorting choices and what Sell all keeps.
- **Sort the inventory automatically:** Each time your inventory opens, the game's own Sort runs on it. Remembered by EpochPact. Reset: `invset autosort 0`.
- **Sort every stash tab automatically:** Each time a stash tab is shown, the game's own Sort runs on it. To sort only some tabs, leave this off and tick them in the list. Remembered by EpochPact. Reset: `invset autosortall 0`.
- **Sell all keeps:** Which items Sell all leaves in your inventory. Remembered by EpochPact. Reset: `invset sellkeep 1`.
- **Inventory and idol pages:** Buttons 1 to 4 on the left of the items and 1 to 3 over the idols. Each page keeps its own items, or its own idols and altar. Only the inventory page shown counts; every idol page counts while Every idol page counts is on. When the inventory page shown is full, items you pick up go to the next page with room. Waiting pages are kept in a file for each character. An item on the cursor comes with you, so you can carry it to another page. Remembered by EpochPact. Reset: `invset pages 1`.
- **Every idol page counts:** The idols and altars on your other idol pages give their bonuses too, as if they were all equipped at once. Turn it off to have only the idol page shown count. Remembered by EpochPact. Reset: `invset idolsall 1`.
- **All idol slots open:** Every idol slot is open, locked and closed ones too, with any idol altar or with none. Idols that sit in an extra slot need this setting: turn it off or remove EpochPact only after you move them. Remembered by EpochPact. Reset: `invset idolslots 0`.
- **Move waiting pages to the stash:** Every item waiting on another page goes to your stash, for when you stop using the pages or remove EpochPact. Items that do not fit keep waiting. The page shown stays where it is.
- **Sort a stash tab automatically:** Sort this stash tab each time it is shown, with the game's own Sort. Remembered by EpochPact.
- **Stash tabs from loot filter:** Read the active loot filter's rules, your stash folders and tabs, and which tab belongs to which rule.
- **Create tabs from loot filter:** Create one stash tab per loot filter rule, free of gold, in a folder named after the filter. Each tab takes the rule's rarity, type, class, level, potential, faction, unique and corruption conditions as its stash priority. Creates a recovery backup.
- **Link a tab to a rule:** Give an existing stash tab the conditions of one loot filter rule as its stash priority, or 0 to clear it. Creates a recovery backup.
- **Sort inventory by filter rule:** Move inventory items into the tab linked to the loot filter rule they match, using the game's exact filter match (affix conditions included). Creates a recovery backup.

## Seçenek listeleri ve kalıcılık

- `optionCatalogs.waypoints` yalnız `noWaypoint=false` kayıtları içerir: 160 harita sahne işaretinden 109 gerçek waypoint.
- 85 eligible kampanya kaydı (41 ana, 44 yan). 148 toplam quest asset'inin test/repeatable/endgame/Minilith kapsamı bu butona dahil değildir.
- Monolith kontrolünde `editable` gerçek runtime koşuludur. Düzenleme EoT/MonolithHub/M_Rest'te; normal corruption 0–50, Empowered 100–65535. Stability üst sınırı seçili difficulty asset'indedir.
- Prophecy asset'in sırası ID değildir; `available=true` seçeneklerini göster. Yuva rank'ları 1/3/6/9. Lens rank/purchased koşulu ve mevcut seçimleri güncel okumadan al; değişikliği preview ile kontrol et.
- CoF rank/Reputation/lens paylaşımı kasa/cycle/solo kurallarını izler. Üyelik ve prophecy karakter kaydını izler; UI profili ile bu ilerleme kayıtlarını karıştırma.
- CoF Exalted/T7 native alanları doğrudan roll katsayısıdır (rank12: 1.5/2). LP uygun native bonusu ölçekler; LP 0–4 ve Weaver's Will istisnaları oyunda kalır.
- Weaver/MG için `factionread` hazır. Weaver rank/Amber/tree yazma, MG yönetimi ve kalıcı mod profili henüz hazır backend kontrolü değildir.

## Hazır 72 stat adı

Aynı full key'e bağlı alias'lar aynı katkıyı değiştirir.

| İsim | SP | Tags | Mode | Girdi birimi |
|---|---:|---:|---|---|
| `strength` | 19 Strength | 0 | added | raw_game_units |
| `vitality` | 20 Vitality | 0 | added | raw_game_units |
| `intelligence` | 21 Intelligence | 0 | added | raw_game_units |
| `dexterity` | 22 Dexterity | 0 | added | raw_game_units |
| `attunement` | 23 Attunement | 0 | added | raw_game_units |
| `health` | 7 Health | 0 | added | raw_game_units |
| `mana` | 8 Mana | 0 | added | raw_game_units |
| `healthregen` | 17 HealthRegen | 0 | added | raw_game_units |
| `manaregen` | 18 ManaRegen | 0 | added | raw_game_units |
| `movespeed` | 9 Movespeed | 0 | increased | fraction |
| `fire` | 13 FireResistance | 0 | added | fraction |
| `cold` | 14 ColdResistance | 0 | added | fraction |
| `lightning` | 15 LightningResistance | 0 | added | fraction |
| `void` | 26 VoidResistance | 0 | added | fraction |
| `necrotic` | 27 NecroticResistance | 0 | added | fraction |
| `poison` | 28 PoisonResistance | 0 | added | fraction |
| `physical` | 64 PhysicalResistance | 0 | added | fraction |
| `allres` | 30 AllResistances | 0 | added | fraction |
| `armor` | 10 Armour | 0 | added | raw_game_units |
| `dodge` | 11 DodgeRating | 0 | added | raw_game_units |
| `stunavoid` | 12 StunAvoidance | 0 | added | raw_game_units |
| `wardretention` | 16 WardRetention | 0 | added | fraction |
| `block` | 29 BlockChance | 0 | added | fraction |
| `blockeffect` | 53 BlockEffectiveness | 0 | added | raw_game_units |
| `endurance` | 75 Endurance | 0 | added | fraction |
| `endurancethreshold` | 76 EnduranceThreshold | 0 | added | raw_game_units |
| `critavoid` | 89 CritAvoidance | 0 | added | fraction |
| `glancing` | 62 GlancingBlowChance | 0 | added | fraction |
| `parry` | 121 ParryChance | 0 | added | fraction |
| `wardregen` | 92 WardRegen | 0 | added | raw_game_units |
| `warddecay` | 119 WardDecayThreshold | 0 | added | raw_game_units |
| `healthleech` | 51 HealthLeech | 0 | added | fraction |
| `freezerate` | 67 FreezeRateMultiplier | 0 | increased | fraction |
| `cooldownrecovery` | 70 IncreasedCooldownRecoverySpeed | 0 | increased | fraction |
| `increasedleech` | 102 IncreasedLeechRate | 0 | increased | fraction |
| `reflect` | 86 PercentReflect | 0 | added | fraction |
| `damagereflected` | 86 PercentReflect | 0 | added | fraction |
| `critchance` | 4 CriticalChance | 0 | increased | fraction |
| `critmulti` | 5 CriticalMultiplier | 0 | increased | fraction |
| `castspeed` | 3 CastSpeed | 0 | increased | fraction |
| `attackspeed` | 2 AttackSpeed | 0 | increased | fraction |
| `meleeattackspeed` | 2 AttackSpeed | 512 | increased | fraction |
| `bowattackspeed` | 2 AttackSpeed | 2048 | increased | fraction |
| `throwingattackspeed` | 2 AttackSpeed | 1024 | increased | fraction |
| `damage` | 0 Damage | 0 | increased | fraction |
| `meleedamage` | 0 Damage | 512 | increased | fraction |
| `bowdamage` | 0 Damage | 2048 | increased | fraction |
| `spelldamage` | 0 Damage | 256 | increased | fraction |
| `throwingdamage` | 0 Damage | 1024 | increased | fraction |
| `dotdamage` | 0 Damage | 4096 | increased | fraction |
| `firedamage` | 0 Damage | 8 | increased | fraction |
| `colddamage` | 0 Damage | 4 | increased | fraction |
| `lightningdamage` | 0 Damage | 2 | increased | fraction |
| `physicaldamage` | 0 Damage | 1 | increased | fraction |
| `voiddamage` | 0 Damage | 16 | increased | fraction |
| `necroticdamage` | 0 Damage | 32 | increased | fraction |
| `poisondamage` | 0 Damage | 64 | increased | fraction |
| `firepen` | 59 Penetration | 8 | added | fraction |
| `coldpen` | 59 Penetration | 4 | added | fraction |
| `lightningpen` | 59 Penetration | 2 | added | fraction |
| `physicalpen` | 59 Penetration | 1 | added | fraction |
| `voidpen` | 59 Penetration | 16 | added | fraction |
| `necroticpen` | 59 Penetration | 32 | added | fraction |
| `poisonpen` | 59 Penetration | 64 | added | fraction |
| `miniondamage` | 0 Damage | 8192 | increased | fraction |
| `minionhealth` | 7 Health | 8192 | added | raw_game_units |
| `minionmovespeed` | 9 Movespeed | 8192 | increased | fraction |
| `minionattackspeed` | 2 AttackSpeed | 8704 | increased | fraction |
| `minioncastspeed` | 3 CastSpeed | 8192 | increased | fraction |
| `minioncritchance` | 4 CriticalChance | 8192 | increased | fraction |
| `minioncritmulti` | 5 CriticalMultiplier | 8192 | increased | fraction |
| `maxcompanions` | 61 MaximumCompanions | 0 | added | raw_game_units |

## 134 SP türü

Her SP için tags/special/extra ile ayrı full key oluşturulabilir; tek isim farklı saldırı/minion/ailment bağlamlarını kapsar.

| ID | SP | ID | SP | ID | SP |
|---:|---|---:|---|---:|---|
| 0 | Damage | 1 | AilmentChance | 2 | AttackSpeed |
| 3 | CastSpeed | 4 | CriticalChance | 5 | CriticalMultiplier |
| 6 | DamageTaken | 7 | Health | 8 | Mana |
| 9 | Movespeed | 10 | Armour | 11 | DodgeRating |
| 12 | StunAvoidance | 13 | FireResistance | 14 | ColdResistance |
| 15 | LightningResistance | 16 | WardRetention | 17 | HealthRegen |
| 18 | ManaRegen | 19 | Strength | 20 | Vitality |
| 21 | Intelligence | 22 | Dexterity | 23 | Attunement |
| 24 | ManaBeforeHealthPercent | 25 | ChannelCost | 26 | VoidResistance |
| 27 | NecroticResistance | 28 | PoisonResistance | 29 | BlockChance |
| 30 | AllResistances | 31 | DamageTakenAsPhysical | 32 | DamageTakenAsFire |
| 33 | DamageTakenAsCold | 34 | DamageTakenAsLightning | 35 | DamageTakenAsNecrotic |
| 36 | DamageTakenAsVoid | 37 | DamageTakenAsPoison | 38 | HealthGain |
| 39 | WardGain | 40 | ManaGain | 41 | AdaptiveSpellDamage |
| 42 | IncreasedAilmentDuration | 43 | IncreasedAilmentEffect | 44 | IncreasedHealing |
| 45 | IncreasedStunChance | 46 | AllAttributes | 47 | IncreasedPotionDropRate |
| 48 | PotionHealth | 49 | PotionSlots | 50 | HasteOnHitChance |
| 51 | HealthLeech | 52 | ElementalResistance | 53 | BlockEffectiveness |
| 54 | None | 55 | IncreasedStunImmunityDuration | 56 | StunImmunity |
| 57 | ManaDrain | 58 | AbilityProperty | 59 | Penetration |
| 60 | CurrentHealthDrain | 61 | MaximumCompanions | 62 | GlancingBlowChance |
| 63 | CullPercentFromPassives | 64 | PhysicalResistance | 65 | CullPercentFromWeapon |
| 66 | ManaCost | 67 | FreezeRateMultiplier | 68 | IncreasedChanceToBeFrozen |
| 69 | ManaEfficiency | 70 | IncreasedCooldownRecoverySpeed | 71 | ReceivedStunDuration |
| 72 | NegativePhysicalResistance | 73 | ChillRetaliationChance | 74 | SlowRetaliationChance |
| 75 | Endurance | 76 | EnduranceThreshold | 77 | NegativeArmour |
| 78 | NegativeFireResistance | 79 | NegativeColdResistance | 80 | NegativeLightningResistance |
| 81 | NegativeVoidResistance | 82 | NegativeNecroticResistance | 83 | NegativePoisonResistance |
| 84 | NegativeElementalResistance | 85 | Thorns | 86 | PercentReflect |
| 87 | ShockRetaliationChance | 88 | LevelOfSkills | 89 | CritAvoidance |
| 90 | PotionHealthConvertedToWard | 91 | WardOnPotionUse | 92 | WardRegen |
| 93 | OverkillLeech | 94 | ManaBeforeWardPercent | 95 | IncreasedStunDuration |
| 96 | MaximumHealthGainedAsEnduranceThreshold | 97 | ChanceToGain30WardWhenHit | 98 | PlayerProperty |
| 99 | ManaSpentGainedAsWard | 100 | AilmentConversion | 101 | PerceivedUnimportanceModifier |
| 102 | IncreasedLeechRate | 103 | MoreFreezeRatePerStackOfChill | 104 | IncreasedDropRate |
| 105 | IncreasedExperience | 106 | PhysicalAndVoidResistance | 107 | NecroticAndPoisonResistance |
| 108 | DamageTakenBuff | 109 | IncreasedChanceToBeStunned | 110 | DamageTakenFromNearbyEnemies |
| 111 | BlockChanceAgainstDistantEnemies | 112 | ChanceToBeCrit | 113 | DamageTakenWhileMoving |
| 114 | ReducedBonusDamageTakenFromCrits | 115 | DamagePerStackOfAilment | 116 | IncreasedAreaForAreaSkills |
| 117 | GlobalConditionalDamage | 118 | ArmourMitigationAppliesToDamageOverTime | 119 | WardDecayThreshold |
| 120 | EffectOfAilmentOnYou | 121 | ParryChance | 122 | CircleOfFortuneLensEffect |
| 123 | TrackerProperty | 124 | UnimportanceModifier | 125 | FreezeImmunity |
| 126 | ChanceToCastForAbility | 127 | ChanceToCastForTags | 128 | AilmentImmunity |
| 129 | AbilityRetaliationChance | 130 | IdolAltarProperty | 131 | GlobalConditionalPenetration |
| 132 | GlobalConditionalCritChance | 133 | GlobalConditionalCritMulti |  |  |

## UI bağlantısı

Proje kökünden Python örneği (aşağıdaki çağrılar UI olayında çalıştırılır):

```python
import json
from pathlib import Path
from tools import cof_backend, monolith_backend, progression_backend, le_session

catalog = json.loads(Path("ui/catalog.json").read_text(encoding="utf-8"))

def on_complete_campaign_click():
    save_id = progression_backend.read()["player"]["id"]
    return progression_backend.apply("questscomplete", save_id, "raise")

def on_unlock_waypoints_click():
    save_id = progression_backend.read()["player"]["id"]
    return progression_backend.apply("waypointsunlock", save_id)

def on_reward_multiplier_change(value):
    return cof_backend.reward_multiplier(value)

# Text cevaplı kontrol örneği, yalnız UI olayında çağrılır:
def on_density_x3_click():
    return le_session.send("density 3", timeout=15)
```

Komut şablonlarına yalnız doğrulanmış parametre koy. `integer_or_none` için Python `None`,
native metin komutunda `none`; çift drop reset için Python `None`, native `reset` kullan.
Kazanç ve bakiyeyi aynı input'a bağlama: `cofreputation` EKLER, `coffavor` mutlak bakiye yazar.

## Kataloğu yenileme

```powershell
py -3 tools/export_ui_catalog.py --refresh
```

Yalnız okumaları çalıştırır. Stats/görev/ödül/waypoint/faction değişikliği, oyun restart'ı veya C panelini açma yapmaz.
Progression okuması kendi normal harita refresh işlemini tamamlayıp önceki açık/kapalı duruma döner.
C yoksa son doğrulanmış `research/live/character-sheet-catalog.txt` metadata'sı kullanılır ve kaynak açıkça etiketlenir.
Exporter runtime SP/alias listesi, tüm normal komutların kapsamı, Python API imzaları, full key'ler, ID tekrarı ve snapshot karakter eşleşmesini doğrular.

## Ayrıntılı kaynaklar

- [GEMINI.md](../GEMINI.md)
- [research/stat-map.md](../research/stat-map.md)
- [research/findings.md](../research/findings.md)
- [docs/stat-editor.md](../docs/stat-editor.md)
- [docs/monster-density.md](../docs/monster-density.md)
- [docs/progression.md](../docs/progression.md)
- [docs/monolith.md](../docs/monolith.md)
- [docs/cof.md](../docs/cof.md)
- [docs/loot-crafting.md](../docs/loot-crafting.md)
- [docs/ce-feature-additions.md](../docs/ce-feature-additions.md)
- [research/factions-1.5.md](../research/factions-1.5.md)
- [research/weaver-1.5.md](../research/weaver-1.5.md)
