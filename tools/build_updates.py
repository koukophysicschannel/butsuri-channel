# -*- coding: utf-8 -*-
"""updates.csv から、トップページの「最近の更新」節を生成する。

    python3 tools/build_updates.py            # 生成して構造検査
    python3 tools/build_updates.py --dry-run  # 差分の要約だけ
    python3 tools/build_updates.py --sync     # 重問の台帳を取り込んでから生成

出力:

    index.html   <!-- BUILD_UPDATES:START / :END --> で囲った範囲だけを差し替える

────────────────────────────────────────────────────────────
なぜ Dropbox ではなくリポジトリの tools/ に置くか
────────────────────────────────────────────────────────────
他の4本（build_site_index.py／build_kakomon.py／build_site_leadalpha.py／
build_site_jugyo.py）はそれぞれの教材フォルダに住んでいるが、更新履歴は
**教材をまたぐ**。どれか1つの教材フォルダに置くと、他の教材の更新を足すたびに
無関係なプロジェクトを開くことになる。updates.csv もろともリポジトリに置けば
Dropbox に依存せず、どのMacからでも回せて、履歴も git に残る。

────────────────────────────────────────────────────────────
「公開済みかどうか」は閲覧時に決める
────────────────────────────────────────────────────────────
CSVの行を全部HTMLに焼き、**公開済みかどうかはページ側のJSが選ぶ**。重問の
juyomon/2026/index.html の settle() と同じ考え方（`002 物理重要問題集/CLAUDE.md`）。

  ・**公開日時**が未来の行は出さない。重問は公開予約を先に台帳へ入れるので、
    「9/16 18:00公開」の行を9/7に載せてしまわないため。18時に回し直す必要もない。
    日付だけでなく時刻まで見る。日付だけで比べると 18:00 公開の行が当日の
    午前中から「公開」扱いになる（2026-09-10 に問31で実際に起きた）。
    時刻は updates.csv の `時刻` 列に持ち、HTMLには data-at として焼く。
    空欄は 00:00 とみなす（リードαは台帳に公開日しか無いのでこちら）。
  ・残った行は全部出す。2026-09-12にスクロール窓へ変えるまでは「新しい7件だけ
    出す」だったが、窓の中でスクロールすれば全部見られるようになったので、
    件数で切る理由が無くなった。とはいえ163問ぶんを全部焼くのは重いので、
    焼く行の数自体は絞ってある（下の「HTMLに焼く行の選び方」参照）。
  ・同じ日付の行はCSVの並び順を保つ（安定ソート）。

したがって**日が経つだけで「最初に見える範囲」が入れ替わる**（窓の高さは
SHOW=7件ぶんなので、開いた瞬間に見えるのは新しい7件のまま）。ビルドが
要るのは updates.csv に行を足したときだけ。

────────────────────────────────────────────────────────────
出所（auto/manual）列と --sync
────────────────────────────────────────────────────────────
`manual` は手で書いた行。`auto:` で始まる行は台帳から機械的に作った行。

`--sync` は **auto: で始まる行を全部捨てて作り直す**。manual の行は読みもしない
ので巻き込まれない。逆に auto: 行を手で直しても次の --sync で消える。
何度走らせても同じ結果になる（冪等）。

取り込み元は重問の2つの台帳・リードαの章台帳・ショートの台帳・大学過去問の
台帳（法政・北大・筑波大・横国）で、`--juyomon`／`--leadalpha`／`--shorts`／
`--kakomon` でその場所を渡す。既定は Dropbox。
**フォルダが無ければ同期は黙って飛ばす**（Dropbox の無いMacでも updates.csv
の描画だけは通す）。

  auto:juyomon          juyomon-mapping.csv  の 公開予約(JST) が入っている行
  auto:juyomon-variant  juyomon-variants.csv の 公開予約(JST) が入っている行
  auto:leadalpha        leadalpha-chapter-schedule.csv の 公開日 が入っている行
  auto:shorts           shorts-mapping.csv の 公開日 が入っていて 履歴 が「載せる」の行
  auto:kakomon          過去問/20_動画/<大学>/thumb-update-progress.csv の 公開予約(JST) が入っている行
                        1動画1行。履歴列の扱いは kakomon_rows() の docstring 参照

公開予約が空の行は取らない。重問の問1〜11は予約運用を始める前に公開されたもので
台帳に公開日が無いため、ここには出てこない（2026-09-07、遡らないと決めた）。

リードαは章が単位で、1章ぶんの全動画が日曜にまとめて public になる。したがって
1章＝1行。`履歴` 列が「載せる」の章だけを取る。第1〜16章は公開済みだが
遡らない方針なので「—」にしてあり、記録としては台帳に残るが更新履歴には出ない
（2026-09-07、清水さんの判断）。

ショートも同じ「履歴」列で載せる／載せないを選ぶ（2026-10-02 導入）。
既存の18本は2026-10-02にYouTube APIから実際のpublishedAtを取得して
公開日列を埋めたが、公開自体は2026-03-15に遡るため「—」にしてあり、
更新履歴には今さら出てこない。新規に撮影・公開したショートだけ「載せる」にする。

飛び先は `juyomon/2026/#qNN` と `leadalpha/#chN`。前者は build_site_index.py が
振っている。後者は build_site_leadalpha.py が元から振っていた。
**あちらのアンカーを消すとリンクが死ぬ**ので、両方セットで直すこと。

────────────────────────────────────────────────────────────
HTMLに焼く行の選び方
────────────────────────────────────────────────────────────
窓を開いた瞬間に見えるのは7件だが、スクロールで遡れる分と、日が経つだけで
「最初に見える範囲」が入れ替われる分とを持たせるため、余分に焼いておく。
とはいえ163問ぶんを全部焼くとトップが倍近くに膨れるので絞る。

    未来日の行は全部 ＋ 過去の新しい PAST 行

**「新しいN行」という単純な上限にしてはいけない。**最初はそうしていたが、
2026-09-07 にリードαの11章ぶんを予約したところ未来日の行が20件に増え、
上限30行のうち過去が10行しか残らなくなった（表示7件に対して余裕3行）。
予約を先に入れるほど過去が押し出される作りだったため、予約を増やすと
いつか表示が7件に届かなくなる。未来と過去を別々に数えれば起きない。

────────────────────────────────────────────────────────────
トップページの書き換えは範囲ガードつき
────────────────────────────────────────────────────────────
2026-08-23 の事故（正規表現で範囲を決めて次の節まで削除した）を踏まえ、
他の4本とまったく同じ作法にしてある。マーカーで囲った範囲だけを置換し、
逆操作で元のHTMLに1バイト違わず戻ることを確かめてから書き出す。
書き出したあと tools/check_html.py に落ちたら元に戻して終了コード1で終わる。
"""
import argparse
import csv
import datetime
import html
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(REPO, "updates.csv")
COLS = ["日付", "種別", "本文", "リンク", "出所"]
# 公開時刻。重問は18:00に予約するので、日付だけで比べると当日の午前から
# 「公開」扱いになってしまう（2026-09-10に問31で実際に起きた）。
# 既存CSVには無い列なので**必須列には入れない**。空なら 00:00 とみなす。
TIME_COL = "時刻"
OUT_COLS = ["日付", TIME_COL, "種別", "本文", "リンク", "出所"]

# 種別ごとの色。トップの分野色をそのまま借りる（新しい色を増やさない）。
#   動画 = accent（黄。サイトの主役である動画の色）
#   ページ = wave（青。新しい読みもの）
#   機能 = mech（緑。サイトの挙動が変わったもの）
#   ショート = electro（紫。重問・リードαの「動画」と見分けがつくように別の色にする）
KIND = {
    "動画":   ("accent",  "動画"),
    "ページ": ("wave",   "ページ"),
    "機能":   ("mech",    "機能"),
    "ショート": ("electro", "ショート"),
}

SHOW = 7   # 窓を開いた瞬間に見える件数の目安。CSSの窓の高さ(7行ぶん)の計算に使う。
           # 2026-09-12にスクロール窓へ変えるまでは「表示の打ち切り件数」だった
           # （超えた分をJSがdisplay:noneで消していた）。今は打ち切らずスクロールで
           # 全部見られるので、SHOWは高さの基準という意味だけが残っている。
PAST = 30  # 焼く「過去の行」の数。未来日の行はこれとは別に全部焼く（上の docstring 参照）。
           # 窓の外はスクロールで遡れるようになったので、以前の15から30に増やした
           # （2026-09-12、清水さんの希望）。

# --sync の取り込み元。Dropbox が無いMacでは同期を飛ばす。
JUYOMON_DIR = os.path.expanduser(
    "~/Library/CloudStorage/Dropbox/002 物理重要問題集")
LEADALPHA_DIR = os.path.expanduser(
    "~/Library/CloudStorage/Dropbox/002 リード/999 抽出")
SHORTS_DIR = os.path.expanduser(
    "~/Library/CloudStorage/Dropbox/002 リード/999 抽出/制作物_リードα/shorts")
KAKOMON_DIR = os.path.expanduser(
    "~/Library/CloudStorage/Dropbox/006 過去問/20_動画")
# 更新履歴に載せる大学過去問: (台帳のあるフォルダ, サイトの /kakomon/<slug>/)。
# 東京理科大の8月分（rikadai-rigaku2026）は載せない方針なので、ここに入れない。
# 横国は台帳（thumb-update-progress.csv）がまだ無いので今は何も出ない。
# 台帳ができれば、この表のまま自動で拾われる。
KAKOMON = [
    ("hosei-2026", "hosei"),
    ("hokkaido-2026", "hokkaido"),
    ("tsukuba-2026", "tsukuba"),
    ("yokokoku-2026", "yokokoku"),
]


class Abort(Exception):
    pass


# ── 重問の台帳から auto: 行を作り直す ──────────────────────────
def core_title(t):
    """別解のYouTubeタイトルから芯だけ取り出す。

    「【別解】保存則を使わず運動方程式で押しきる｜物理重要問題集 力学 問36【高校物理】」
      → 「保存則を使わず運動方程式で押しきる」
    定型の飾りが付かなくなっても壊れないよう、無ければ素通しにする。
    """
    t = t.strip()
    if t.startswith("【別解】"):
        t = t[len("【別解】"):]
    return t.split("｜", 1)[0].strip()


def juyomon_rows(base):
    """公開予約(JST) が入っている行だけを auto: 行にして返す。

    予約が空の行（問1〜11 と未予約127問）は取らない。
    """
    # 2026-11-24 から台帳CSVは 002 物理重要問題集/台帳/ にある。旧配置（直下）も許す。
    ledger_dir = os.path.join(base, "台帳")
    if not os.path.isdir(ledger_dir):
        ledger_dir = base
    mapping = os.path.join(ledger_dir, "juyomon-mapping.csv")
    variants = os.path.join(ledger_dir, "juyomon-variants.csv")
    if not os.path.exists(mapping):
        raise Abort(f"重問の台帳が見つかりません: {mapping}")

    out = []
    with open(mapping, encoding="utf-8-sig") as fp:
        for r in csv.DictReader(fp):
            d = (r.get("公開予約(JST)") or "").strip()
            if not d:
                continue
            num, gist = r["num"].strip(), (r.get("趣旨") or "").strip()
            out.append({
                "日付": d[:10], TIME_COL: d[11:16], "種別": "動画",
                "本文": f'重要問題集 問{num}「{gist}」を公開',
                "リンク": f"juyomon/2026/#q{num}", "出所": "auto:juyomon",
            })

    if os.path.exists(variants):
        with open(variants, encoding="utf-8-sig") as fp:
            for r in csv.DictReader(fp):
                d = (r.get("公開予約(JST)") or "").strip()
                if not d:
                    continue
                num = r["親num"].strip()
                out.append({
                    "日付": d[:10], TIME_COL: d[11:16], "種別": "動画",
                    "本文": f'重要問題集 問{num} 別解「{core_title(r.get("タイトル",""))}」を公開',
                    "リンク": f"juyomon/2026/#q{num}", "出所": "auto:juyomon-variant",
                })
    return out


def leadalpha_rows(base):
    """公開日が入っていて、履歴が「載せる」の章だけを1行ずつ返す。

    リードαは章がまとまって公開されるので、1章＝1行。重問のように
    1動画1行にすると、1つの日曜で25行が並んで更新履歴が埋まってしまう。
    """
    sched = os.path.join(base, "leadalpha-chapter-schedule.csv")
    if not os.path.exists(sched):
        raise Abort(f"リードαの章台帳が見つかりません: {sched}")

    out = []
    with open(sched, encoding="utf-8-sig") as fp:
        for r in csv.DictReader(fp):
            d = (r.get("公開日") or "").strip()
            if not d or (r.get("履歴") or "").strip() != "載せる":
                continue
            ch, title, n = r["章"].strip(), r["章題"].strip(), r["問数"].strip()
            out.append({
                "日付": d[:10], TIME_COL: "", "種別": "動画",
                "本文": f"リードα 第{ch}章「{title}」全{n}問を公開",
                "リンク": f"leadalpha/#ch{ch}", "出所": "auto:leadalpha",
            })
    return out


def shorts_rows(base):
    """公開日が入っていて、履歴が「載せる」の行だけを1行ずつ返す。

    リードαの履歴列と同じ考え方（`002 リード/999 抽出/leadalpha-chapter-schedule.csv`）。
    既存ショート18本は2026-03-15に遡って公開日が埋まるが、過去分を更新履歴に
    今さら載せる意味は無いので「—」にしてある。今後の新規ショートは
    撮影・公開のたびにこの列を「載せる」にすれば、ここで自動的に拾われる。
    """
    mapping = os.path.join(base, "shorts-mapping.csv")
    if not os.path.exists(mapping):
        raise Abort(f"ショートの台帳が見つかりません: {mapping}")

    out = []
    with open(mapping, encoding="utf-8-sig") as fp:
        for r in csv.DictReader(fp):
            d = (r.get("公開日") or "").strip()
            if not d or (r.get("履歴") or "").strip() != "載せる":
                continue
            title = (r.get("タイトル案") or "").strip()
            out.append({
                "日付": d[:10], TIME_COL: d[11:16], "種別": "ショート",
                "本文": f"ショート『{title}』を公開",
                "リンク": "#shorts", "出所": "auto:shorts",
            })
    return out


def kakomon_rows(base):
    """大学過去問の台帳から、1動画1行の auto: 行を返す。

    台帳は各大学フォルダの thumb-update-progress.csv。公開予約(JST) が入っている
    行だけを取る（重問と同じ）。公開日時を過ぎたかどうかはページ側のJSが決める。

      「過去問 法政大 第1問(1)〜(4)「板の上と吊るされた物体を同時に解く」を公開」
      リンク先は大学のページ kakomon/<slug>/

    タイトル（例: 「板の上と…を同時に解く｜法政大 理工ほか 物理2026 第1問(1)〜(4)【高校物理】」）
    から、趣旨（｜の前）・大学名（｜の次の語）・大問と小問（「物理2026」の次〜【）を
    取り出す。形が合わない行は黙って捨てずに Abort する（文言が壊れたまま公開しない）。

    載せる／載せないは台帳の「履歴」列で切り替える。列が無い台帳、または空欄は
    「載せる」。「—」「載せない」の行は載せない。
    **注意**: 各大学の publish_setup.py は LEDGER_FIELDS だけを書き戻すので、
    履歴列を手で足しても、次にその大学の publish_setup.py を回すと消える。
    恒久的に使うなら、そちらの LEDGER_FIELDS にも「履歴」を足すこと。
    """
    out = []
    for folder, slug in KAKOMON:
        ledger = os.path.join(base, folder, "thumb-update-progress.csv")
        if not os.path.exists(ledger):
            print(f"過去問の同期を飛ばしました（{folder} は台帳がありません）。")
            continue
        with open(ledger, encoding="utf-8-sig") as fp:
            for r in csv.DictReader(fp):
                d = (r.get("公開予約(JST)") or "").strip()
                if not d:
                    continue
                if (r.get("履歴") or "").strip() in ("—", "-", "載せない"):
                    continue
                title = (r.get("タイトル") or "").strip()
                m = re.match(r"^(.+?)｜(\S+)\s.*?物理\d{4}\s+(第\d+問.*?)【", title)
                if not m:
                    raise Abort(f"過去問のタイトルから大学名・設問を取り出せません"
                                f"（{folder} {r.get('問')}）: {title}")
                gist, univ, part = (x.strip() for x in m.groups())
                out.append({
                    "日付": d[:10], TIME_COL: d[11:16], "種別": "動画",
                    "本文": f"過去問 {univ} {part}「{gist}」を公開",
                    "リンク": f"kakomon/{slug}/", "出所": "auto:kakomon",
                })
    return out


def sync(base, la_base, shorts_base, kk_base):
    """auto: で始まる行を捨てて作り直す。manual の行は読みもしない。

    戻り値は (消した数, 入れた数, 手つかずの manual 行数)。
    """
    with open(LEDGER, encoding="utf-8-sig") as fp:
        old = list(csv.DictReader(fp))
    kept = [r for r in old if not (r.get("出所") or "").startswith("auto:")]
    fresh = juyomon_rows(base)
    if os.path.isdir(la_base):
        fresh += leadalpha_rows(la_base)
    else:
        print(f"リードαの同期は飛ばしました（{la_base} がありません）。")
    if os.path.isdir(shorts_base):
        fresh += shorts_rows(shorts_base)
    else:
        print(f"ショートの同期は飛ばしました（{shorts_base} がありません）。")
    if os.path.isdir(kk_base):
        fresh += kakomon_rows(kk_base)
    else:
        print(f"過去問の同期は飛ばしました（{kk_base} がありません）。")

    rows = kept + fresh
    rows.sort(key=lambda r: r["日付"].strip(), reverse=True)

    tmp = LEDGER + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as fp:
        # csv の既定は CRLF。手で書いた行と混ざると全行が差分に見えるので LF に揃える。
        w = csv.DictWriter(fp, fieldnames=OUT_COLS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in OUT_COLS})
    os.replace(tmp, LEDGER)
    return len(old) - len(kept), len(fresh), len(kept)


def load():
    if not os.path.exists(LEDGER):
        raise Abort(f"{LEDGER} がありません。")
    with open(LEDGER, encoding="utf-8-sig") as fp:
        rows = list(csv.DictReader(fp))
    if not rows:
        raise Abort("updates.csv に行がありません。")

    missing = [c for c in COLS if c not in rows[0]]
    if missing:
        raise Abort(f"updates.csv に列がありません: {missing}")

    for i, r in enumerate(rows, start=2):
        d = (r["日付"] or "").strip()
        try:
            datetime.date.fromisoformat(d)
        except ValueError:
            raise Abort(f"{i}行目: 日付が YYYY-MM-DD ではありません: {d!r}")
        t = (r.get(TIME_COL) or "").strip()
        if t:
            try:
                datetime.time.fromisoformat(t)
            except ValueError:
                raise Abort(f"{i}行目: 時刻が HH:MM ではありません: {t!r}")
        if (r["種別"] or "").strip() not in KIND:
            raise Abort(f"{i}行目: 種別は {'／'.join(KIND)} のどれかです: {r['種別']!r}")
        if not (r["本文"] or "").strip():
            raise Abort(f"{i}行目: 本文が空です。")
        link = (r["リンク"] or "").strip()
        if link:
            if link.startswith("/") or "://" in link:
                raise Abort(f"{i}行目: リンクはリポジトリ内の相対パスで書きます: {link!r}")
            # 飛び先が実在するか。index.html を省いたディレクトリ指定も許す。
            path, _, frag = link.partition("#")
            target = os.path.join(REPO, path)
            page = target if os.path.isfile(target) else os.path.join(target, "index.html")
            if not os.path.isfile(page):
                raise Abort(f"{i}行目: リンク先が見つかりません: {link}")
            # #qNN のような飛び先は、そのidが本当にあるかまで見る。
            # build_site_index.py がアンカーを振るのをやめたら、ここで気づける。
            if frag:
                html_src = open(page, encoding="utf-8").read()
                if f'id="{frag}"' not in html_src:
                    raise Abort(f'{i}行目: リンク先に id="{frag}" がありません: {link}')

    # 新しい順。日付が同じならCSVの並び順を保つ（sortedは安定）。
    return sorted(rows, key=lambda r: r["日付"].strip(), reverse=True)


# ── トップページ（範囲ガードつき） ──────────────────────────────────
START = "  <!-- BUILD_UPDATES:START この節は tools/build_updates.py が管理します -->\n"
END = "  <!-- BUILD_UPDATES:END -->\n"
# 行頭に固定する。^ を付けないと、字下げを変えたときに前の字下げの余りが
# 行頭に取り残される（START が前の行の空白の途中から一致してしまうため）。
BLOCK_RE = re.compile(r"^" + re.escape(START) + r".*?^" + re.escape(END),
                      re.S | re.M)
# ヒーローの直後・「教材から探す」の直前に置く。①②③の探す導線とは別物なので
# .steplabel は使わず、節そのものに見出しを持たせる。
ANCHOR_RE = re.compile(r'(  </header>\n\n)(  <div class="findbar">)')


def esc(s):
    return html.escape(s.strip(), quote=True)


def rows_html(rows):
    out = []
    for r in rows:
        d = r["日付"].strip()
        color, label = KIND[r["種別"].strip()]
        link = (r["リンク"] or "").strip()
        md = f"{int(d[5:7])}/{int(d[8:10])}"
        body = esc(r["本文"])
        at = at_iso(r)
        tag = (f'<a class="upd-row" href="{esc(link)}" data-date="{d}" data-at="{at}" '
               f'style="--k:var(--{color})">'
               if link else
               f'<span class="upd-row" data-date="{d}" data-at="{at}" '
               f'style="--k:var(--{color})">')
        close = "</a>" if link else "</span>"
        arrow = '<span class="upd-go mono" aria-hidden="true">→</span>' if link else ""
        out.append(
            f'        {tag}'
            f'<time class="upd-date mono" datetime="{d}">{md}</time>'
            f'<span class="upd-kind mono">{label}</span>'
            f'<span class="upd-text">{body}</span>{arrow}{close}\n')
    return "".join(out)


# フェードとヒントは行データに関係ない静的なUI装飾。.upd-window(窓の外枠)に
# 絶対配置してあるので、中の .upd-scroll がスクロールしても位置がずれない。
# 表示のON/OFFはindex.html側のJS（DOMContentLoaded後のscript）が担当する。
PEEK_ICON = ('<svg viewBox="0 0 24 24" fill="none" aria-hidden="true">'
             '<path d="M6 9l6 6 6-6" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def section(rows):
    # .upd-window が窓の外枠、中の .upd-scroll だけがスクロールする
    # （2026-09-12、固定7件表示から変更）。高さはCSS側で --upd-row-h × SHOW(7)
    # に固定してあり、焼いた行が7件を超えても窓の中でスクロールして遡れる。
    # 見出し(.upd-h)は窓の外に置き、スクロールしても動かない。
    return (
        START +
        '  <section class="updates" id="updates" aria-labelledby="updates-h" hidden>\n'
        '    <h2 class="upd-h" id="updates-h">最近の更新</h2>\n'
        '    <div class="upd-window">\n'
        '      <div class="upd-scroll">\n'
        + rows_html(rows) +
        '      </div>\n'
        '      <div class="upd-fade top" aria-hidden="true"></div>\n'
        '      <div class="upd-fade bottom" aria-hidden="true"></div>\n'
        f'      <p class="upd-peek mono" aria-hidden="true">過去分もスクロールで{PEEK_ICON}</p>\n'
        '    </div>\n'
        '  </section>\n' + END)


def patch_top(src, rows):
    """マーカーで囲った1節だけを差し替える。逆操作で元に戻ることを確かめて返す。"""
    block = section(rows)
    old = BLOCK_RE.search(src)
    if old:
        out = BLOCK_RE.sub(lambda _m: block, src, count=1)
        back = out.replace(block, old.group(0), 1)
    else:
        a = ANCHOR_RE.search(src)
        if not a:
            raise Abort("ヒーロー直後（</header> と .findbar の間）が見つかりません。"
                        "トップの構造が変わっています。")
        out = src[:a.end(1)] + block + "\n" + src[a.end(1):]
        back = out.replace(block + "\n", "", 1)
    if back != src:
        raise Abort("逆操作でトップが元に戻りませんでした。想定外の書き換えが起きています。")
    if CSS_MARK not in out:
        raise Abort(f"トップに更新節のCSS（{CSS_MARK}）がありません。先にCSSを入れてください。")
    return out


JST = datetime.timezone(datetime.timedelta(hours=9))


def at_of(r):
    """行の公開日時（JST）。時刻が空なら 00:00 とみなす。

    juyomon/2026/ の settle() は data-pub の**日時**と閲覧時刻を比べている。
    こちらも同じ土俵に乗せるため、日付だけでなく時刻まで持って比較する。
    """
    d = (r["日付"] or "").strip()
    t = (r.get(TIME_COL) or "").strip() or "00:00"
    return datetime.datetime.fromisoformat(f"{d}T{t}:00").replace(tzinfo=JST)


def at_iso(r):
    """data-at 属性に焼く文字列。例 '2026-09-10T18:00:00+09:00'。"""
    return at_of(r).isoformat()


def to_bake(rows):
    """焼く行を選ぶ。未来日は全部、過去は新しい PAST 行だけ。

    rows は日付の降順。未来の行が何件あっても過去が PAST 行残るので、
    表示件数(SHOW)に届かなくなることがない。

    「未来」は**日時**で判定する。日付だけで見ると、18:00公開の行が当日の
    午前中から過去扱いになる（2026-09-10 に問31で実際に起きた）。
    """
    now = datetime.datetime.now(JST)
    out, past = [], 0
    for r in rows:
        if at_of(r) > now:
            out.append(r)
        elif past < PAST:
            out.append(r)
            past += 1
    return out


CSS_MARK = "/* ── 最近の更新"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sync", action="store_true",
                    help="重問の台帳から auto: 行を作り直してから生成する")
    ap.add_argument("--juyomon", default=JUYOMON_DIR,
                    help="重問の台帳があるフォルダ（既定は Dropbox）")
    ap.add_argument("--leadalpha", default=LEADALPHA_DIR,
                    help="リードαの章台帳があるフォルダ（既定は Dropbox）")
    ap.add_argument("--shorts", default=SHORTS_DIR,
                    help="ショートの台帳があるフォルダ（既定は Dropbox）")
    ap.add_argument("--kakomon", default=KAKOMON_DIR,
                    help="大学過去問の各大学フォルダがある場所（既定は Dropbox）")
    a = ap.parse_args()

    if a.sync:
        base = os.path.expanduser(a.juyomon)
        if not os.path.isdir(base):
            # Dropbox の無いMacでも描画だけは通す。同期しなかったことは必ず告げる。
            print(f"同期を飛ばしました（{base} がありません）。"
                  "updates.csv の中身をそのまま描画します。")
        elif a.dry_run:
            print("--dry-run のため同期していません（--sync は updates.csv を書き換えます）。")
        else:
            try:
                gone, made, manual = sync(base, os.path.expanduser(a.leadalpha),
                                          os.path.expanduser(a.shorts),
                                          os.path.expanduser(a.kakomon))
                print(f"■ 同期  auto行 {gone} → {made} に入れ替え／manual {manual}行は手つかず")
            except Abort as e:
                sys.exit(f"停止: {e}")

    try:
        rows = load()
        top_path = os.path.join(REPO, "index.html")
        src = open(top_path, encoding="utf-8").read()
        out = patch_top(src, to_bake(rows))
    except Abort as e:
        sys.exit(f"停止: {e}")

    today = datetime.date.today().isoformat()
    baked = to_bake(rows)
    live = [r for r in rows if r["日付"].strip() <= today][:SHOW]
    ahead = [r for r in rows if r["日付"].strip() > today]
    # 窓(SHOW=7件)からあふれた過去分。焼かれてさえいれば(PAST以内)スクロールで見え、
    # 焼かれていなければ(PASTを超えた)CSVに残るだけでHTMLからは消える。
    past_overflow = [r for r in rows if r["日付"].strip() <= today][SHOW:]
    scrollable = [r for r in past_overflow if r in baked]
    gone = [r for r in past_overflow if r not in baked]

    print(f"■ updates.csv {len(rows)}行 → {len(baked)}行をHTMLに焼き"
          f"（未来{len(ahead)}＋過去{len(baked) - len(ahead)}）、"
          f"窓を開いた瞬間は新しい{SHOW}件、残りはスクロールで遡れる")
    print(f"  最初に見える{len(live)}件（{today} 時点）:")
    for r in live:
        print(f"    {r['日付']}  {r['種別']:<3}  {r['本文']}")
    if ahead:
        print(f"  まだ出ない{len(ahead)}件（公開日が先）:")
        for r in ahead:
            print(f"    {r['日付']}  {r['種別']:<3}  {r['本文']}")
    if scrollable:
        print(f"  スクロールで遡れる{len(scrollable)}件:")
        for r in scrollable[:5]:
            print(f"    {r['日付']}  {r['種別']:<3}  {r['本文']}")
        if len(scrollable) > 5:
            print(f"    … ほか{len(scrollable) - 5}件")
    if gone:
        print(f"  HTMLに焼かれていない{len(gone)}件（CSVには残るがPAST={PAST}を超えた）:")
        for r in gone[:5]:
            print(f"    {r['日付']}  {r['種別']:<3}  {r['本文']}")
        if len(gone) > 5:
            print(f"    … ほか{len(gone) - 5}件")
    print(f"  index.html  {len(src.encode('utf-8')):,} → {len(out.encode('utf-8')):,} bytes")

    if a.dry_run:
        print("\n--dry-run のため書き出していません。")
        return

    top_path = os.path.join(REPO, "index.html")
    open(top_path, "w", encoding="utf-8").write(out)

    chk = os.path.join(REPO, "tools", "check_html.py")
    if os.path.exists(chk):
        r = subprocess.run([sys.executable, chk], capture_output=True, text=True)
        if r.returncode != 0:
            open(top_path, "w", encoding="utf-8").write(src)
            print("\n" + (r.stdout or "") + (r.stderr or ""))
            sys.exit("構造検査に落ちたので、index.html を元に戻しました。")
        print("\n構造検査 OK")
    print(f"完了  {datetime.datetime.now().isoformat(timespec='seconds')}")


if __name__ == "__main__":
    main()
