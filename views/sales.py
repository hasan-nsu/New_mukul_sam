"""দিনের বিল — the day bill. Every item is saved the moment it is added."""
from datetime import date as _date

import streamlit as st

from core import services as sv, ui
from core.ui import t, money


def short_name(row) -> str:
    """Product name without the category word (the category shows as a badge)."""
    n, cat = row["product_name"], row.get("category", "")
    return n[len(cat):].strip() if cat and n.startswith(cat) else n


def _safe(fn, *a, **k):
    try:
        fn(*a, **k)
    except Exception:
        ui.flash("err", t("❌ সেভ হয়নি — ইন্টারনেট সমস্যা। একটু পরে আবার চেষ্টা করুন।",
                          "❌ Not saved — internet problem. Try again in a moment."))


def _bill_date(c) -> str:
    if c.is_admin:
        return st.session_state.get("bill_date", sv.today())
    return sv.today()


def _current_party(c):
    return None     # simple app: every sale is to a normal customer


def _add(pid: str):
    c = ui.ctx()
    p = sv.products(c, active_only=False)
    r = p[p["id"] == pid]
    if not len(r):
        return
    try:
        row = sv.add_line(c, r.iloc[0].to_dict(), _current_party(c), _bill_date(c))
    except Exception:
        ui.flash("err", t("❌ পণ্য যোগ হয়নি — ইন্টারনেট সমস্যা। আবার চাপুন।", "❌ Item not added — internet problem. Tap again."))
        return
    st.session_state["_fresh"] = row["id"]
    ui.focus(f"pr_{row['id']}")


def page():
    c = ui.ctx()
    ui.flash_show()
    left, mid = st.columns([1.0, 2.2], gap="medium")

    with left:
        with st.container(border=True):
            ui.product_search(c, _add)
            ui.product_buttons(c, _add, height=600)

    with mid:
        _bill(c)





def _bill(c):
    d = _bill_date(c)
    all_lines = sv.with_cover(c, sv.day_lines(c, d))
    # After the evening save the bill box starts empty again; saved items stay
    # visible in a folded list (and in "কার কাছে কত" below).
    if len(all_lines) and d == sv.today():
        lines = all_lines[all_lines["status"] != sv.SAVED]
        saved = all_lines[all_lines["status"] == sv.SAVED]
    else:
        lines, saved = all_lines, all_lines.iloc[0:0] if len(all_lines) else all_lines
    with st.container(border=True):
        h1, h2, h3 = st.columns([1.3, 1.4, 1.6], vertical_alignment="center")
        h1.markdown(f"### {t('আজকের বিল', 'Today’s bill') if d == sv.today() else t('বিল', 'Bill')}")
        if c.is_admin:
            picked = h2.date_input(t("তারিখ", "Date"), value=_date.fromisoformat(d), key="bill_date_pick",
                                   label_visibility="collapsed")
            if picked.isoformat() != d:
                st.session_state["bill_date"] = picked.isoformat()
                st.rerun()
        else:
            h2.markdown(f"<div class='nm-muted'>{ui.date_label(d)}</div>", unsafe_allow_html=True)
        drafts = int((lines["status"] != sv.SAVED).sum()) if len(lines) else 0
        if len(all_lines) and drafts == 0:
            h3.markdown(ui.tag(t("✓ বিল সেভ হয়েছে", "✓ Bill saved"), "#14663F", "#E8F5EE"), unsafe_allow_html=True)
        else:
            h3.markdown(ui.tag(t("✓ খসড়া নিজে থেকেই রাখা হচ্ছে", "✓ Draft is kept automatically"), "#14663F", "#E8F5EE"),
                        unsafe_allow_html=True)

        # the lines
        if len(saved):
            with st.expander(t(f"✓ আজ আগে সেভ করা বিক্রি — {ui.qty(saved['qty'].sum())}টি পণ্য · {money(saved['line_total'].sum())}",
                               f"✓ Already saved today — {int(saved['qty'].sum())} items · {money(saved['line_total'].sum())}")):
                for _, r in saved.iterrows():
                    _row(c, r.to_dict())
        with st.container(height=520, border=False):
            if not len(lines):
                ui.empty_state("🧾", t("বিলে এখনো কোনো পণ্য নেই", "No items on the bill yet"),
                               t("বাম দিক থেকে পণ্যে চাপুন বা খুঁজুন।<br>দাম লিখে Enter চাপলে আবার খোঁজার ঘরে ফিরে যাবে।",
                                 "Tap or search a product on the left.<br>Type the price and press Enter to go back to search."))
            for _, r in lines.iterrows():
                _row(c, r.to_dict())

        # totals + save
        total = lines["line_total"].sum() if len(lines) else 0
        flagged = lines[lines["issue"] == sv.YES]["line_total"].sum() if len(lines) else 0
        items = lines["qty"].sum() if len(lines) else 0
        f1, f2 = st.container(key="bill_foot").columns([1.4, 1], vertical_alignment="center")
        f1.markdown(f"<div class='nm-muted'>{t('এই বিলে মোট', 'This bill')} ({ui.qty(items)}{t('টি পণ্য', ' items')})</div>"
                    f"<div class='nm-total'>{money(total)}</div>", unsafe_allow_html=True)
        if flagged > 0.5:   # quiet: only when something is unpaid
            f2.markdown(f"<div class='nm-quiet' style='text-align:right'>{t('টাকা পাওয়া', 'Received')} <b>{money(total - flagged)}</b><br>"
                        f"🔴 {t('বাকি', 'Unpaid')} <b>{money(flagged)}</b></div>", unsafe_allow_html=True)
        if len(saved):
            st.caption(t(f"আজ সব মিলিয়ে বিক্রি: {money(all_lines['line_total'].sum())}",
                         f"All sales today: {money(all_lines['line_total'].sum())}"))
        missing = int(((lines["price"] <= 0)).sum()) if len(lines) else 0
        if st.button(t("✅ দিনের বিল সেভ করুন", "✅ Save the day’s bill"), type="primary", width="stretch", key="save_day"):
            if missing:
                st.error(t(f"{ui.qty(missing)}টি পণ্যের দাম লেখা হয়নি। দাম লিখে আবার সেভ করুন।",
                           f"{missing} items have no price. Enter the prices and save again."))
            else:
                try:
                    n = sv.save_day(c, d)
                    ui.flash("ok", t(f"✅ দিনের বিল সেভ হয়েছে ({ui.qty(n)}টি নতুন পণ্য)। ধন্যবাদ!",
                                     f"✅ Day bill saved ({n} new items). Thank you!"))
                    st.rerun()
                except Exception:
                    ui.save_failed_msg()


def _row(c, row):
    ui.line_row(
        row["id"], row["category"], short_name(row),
        row["party_name"], row["qty"], row["price"], row["note"], sv.issue_state(row),
        row["unit_cost"], sv.can_edit(c, row),
        on_qty=lambda v, row=row: _safe(sv.update_line, c, row, qty=v),
        on_price=lambda v, row=row: _safe(sv.update_line, c, row, price=v),
        on_note=lambda v, row=row: _safe(sv.update_line, c, row, note=v),
        on_issue=lambda v, row=row: ui.issue_click(c, row),
        on_remove=lambda row=row: _safe(sv.delete_line, c, row),
        sub=_pills(row))


def _pills(row) -> str:
    """Red 'বাকি ৳…' (and green 'আংশিক শোধ') box after the name — only for unpaid items with a price."""
    if row["issue"] != sv.YES or sv.num(row["line_total"]) <= 0:
        return ""
    return "</span>" + ui.cover_status(True, row.get("covered", 0), row["line_total"])[0] + "<span>"
