// Display translations only. Original catalog values and evidence stay unchanged.
export const nonEnglishScript=/[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]/;
const translations=[
 ["また、反転液晶を採用することでよりシックな仕上げにしています。", "A negative LCD provides a more subdued finish."],
 ["強度と耐久性に優れたインビスタ社のファブリックに対する登録商標です", "is a registered trademark for INVISTA fabric with high strength and durability"],
 ["カーボンファイバー強化樹脂", "Carbon-fiber reinforced resin"],
 ["コンポジットバンド（メタル／樹脂）", "Composite band (metal / resin)"],
 ["ワンプッシュ三つ折れ式中留", "One-touch three-fold clasp"],
 ["耐衝撃構造（ショックレジスト）", "Shock-resistant structure"],
 ["カーボンコアガード構造", "Carbon Core Guard structure"],
 ["バンド装着可能サイズ", "Compatible wrist size"],
 ["使用電源・電池寿命", "Power supply and battery life"],
 ["マルチアラーム１本・時報", "One multi-function alarm and hourly time signal"],
 ["報音フラッシュ機能（アラーム／時報／タイマー連動発光）", "Flash alert (flashes with alarm, hourly signal and timer)"],
 ["フルオートカレンダー", "Full auto-calendar"],
 ["LEDバックライト（スーパーイルミネーター、残照機能付き）", "LED backlight (Super Illuminator, afterglow)"],
 ["ストップウオッチ（1/100秒（0’00’’00～59’59’’99）、1秒（1:00’00’’～23:59’59’’）、24時間計）、スプリット付き）", "Stopwatch (1/100 second from 0:00:00 to 59:59.99; 1 second from 1:00:00 to 23:59:59; 24-hour capacity; split times)"],
 ["タイマー（セット単位：1秒、最大セット：24時間、1秒単位で計測、オートリピート）", "Timer (1-second settings and measurement; up to 24 hours; auto-repeat)"],
 ["12/24時間制表示切替", "12/24-hour format selection"],
 ["平均月差：", "Average monthly accuracy: "],
 ["発売年月", "Release month"],
 ["基本情報", "Basic information"],
 ["外装", "Exterior"],
 ["時計機能", "Watch functions"],
 ["クロスバンド", "Cloth band"],
 ["無垢バンド", "Solid-link band"],
 ["報音フラッシュ機能", "Flash alert"],
 ["ストップウオッチ", "Stopwatch"],
 ["タイマー", "Timer"],
 ["アラーム", "Alarm"],
 ["ライトカラー", "Light color"],
 ["ライト", "Light"],
 ["カレンダー", "Calendar"],
 ["表面加工", "Surface treatment"],
 ["ブラックIP（ベゼル部）", "Black ion-plated bezel"],
 ["電池寿命：約", "Battery life: approximately "],
 ["税込", "including tax"],
 ["構造", "Structure"],
 ["価格", "Price"],
 ["その他", "Other functions"],
 ["CORDURA® は、", "CORDURA® "],
 ["秒", " seconds"],

 ['メタルバンド（チタンバンド／但し、中留二つ折れ部ステンレススチール）','Titanium band (stainless-steel folding clasp section)'],
 ['無垢バンド コンポジットバンド（メタル／樹脂） ワンプッシュ三つ折れ式中留','Solid-link composite band (metal / resin); one-touch three-fold clasp'],
 ['メタルバンド（チタンムクバンド）','Solid titanium band'],
 ['メタルバンド（ステンレススチール）','Stainless steel band'],
 ['両面反射防止コーティングサファイアガラス','Sapphire crystal with anti-reflective coating on both surfaces'],
 ['サファイアガラスベゼルリング','Sapphire glass bezel ring'],
 ['ケースサイズ（縦×横×厚さ）','Case size (length × width × thickness)'],
 ['精度・ワールドタイム機能・アラーム機能','Accuracy / world time / alarms'],
 ['日常生活用防水','Water resistant for everyday use (rating not specified)'],
 ['バイオマスプラスチック','bio-based plastic'],
 ['ケース・ベゼル材質','Case and bezel material'],
 ['メーカー希望小売価格','Manufacturer suggested retail price'],
 ['予定','Scheduled'],
 ['ステンレススチール','Stainless steel'],
 ['ワールドタイム機能','World time'],
 ['球面・曲面ガラス','Spherical / curved glass'],
 ['サファイアガラス','Sapphire glass'],
 ['モジュール番号','Module number'],
 ['デュアルカーブ','Dual-curved'],
 ['トップページ','Home'],
 ['樹脂ガラス','Resin glass'],
 ['樹脂バンド','Resin band'],
 ['無機ガラス','Mineral glass'],
 ['製品仕様','Product specifications'],
 ['仕様一覧','Specifications'],
 ['ブラック','Black'],['ホワイト','White'],['レッド','Red'],['ブルー','Blue'],
 ['チタン','Titanium'],['樹脂','Resin'],['バンド','Band'],['ガラス','Glass'],
 ['防水性','Water resistance'],['質量','Weight'],['精度','Accuracy'],
].sort((a,b)=>b[0].length-a[0].length);
export function englishText(value){
 let text=String(value).replace(/colours?/gi,word=>word[0]==='C'?'Color'+(word.toLowerCase().endsWith('s')?'s':''):'color'+(word.toLowerCase().endsWith('s')?'s':''));
 if(!nonEnglishScript.test(text))return text;
 text=text.replace(/(\d{4})年(\d{1,2})月(?!予定)/g,(_,year,month)=>year+'-'+month.padStart(2,'0'));
 text=text.replace(/(\d+)年(?!\d)/g,'$1 years');
 text=text.replace(/(\d{4})年(\d{1,2})月予定/g,(_,year,month)=>'scheduled for '+new Intl.DateTimeFormat('en',{month:'long',timeZone:'UTC'}).format(new Date(Date.UTC(Number(year),Number(month)-1,1)))+' '+year);
 text=text.replace(/(\d+(?:\.\d+)?)気圧防水/g,'$1-bar water resistance');
 for(const [original,translated] of translations)text=text.split(original).join(translated);
 text=text.replace(/／/g,' / ').replace(/（/g,' (').replace(/）/g,')');
 return nonEnglishScript.test(text)?'English translation pending; see the linked source record.':text;
}
