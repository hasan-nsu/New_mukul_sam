"""📦 স্টক ইন — what came into the shop: date, product, quantity, buying price, note.
The buying price is only for information (latest price is shown); it never touches the cash box."""
from datetime import date as _date

import streamlit as st

from core import config, services as sv, ui
from core.ui import t, money


def page():
    c: sv.Ctx = st.session_state["_ctx"]
    ui.flash_show()
    cart = st.session_state.setdefault("si_cart", [])
    last_cost = {}
    ps = sv.price_stats(c)
    if len(ps):
        last_cost = ps["last_cost"].to_dict()

    def add(pid):
        p = sv.products(c, active_only=False)
        r = p[p["id"] == pid]
        if not len(r):
            return
        r = r.iloc[0]
        uid = sv.new_id("C").replace("-", "")
        cart.append({"uid": uid, "id": pid, "name": r["name"], "cat": r["category"], "qty": 1, "price": "",
                     "last": last_cost.get(pid, 0)})
        st.session_state["_fresh"] = uid
        ui.focus(f"pr_{uid}")

    left, right = st.columns([1.0, 2.2], gap="medium")
    with left:
        with st.container(border=True):
            ui.product_search(c, add, key="search")
            ui.product_buttons(c, add, key="pbuy", height=600)
    with right:
        with st.container(border=True):
            hh1, hh2 = st.columns([2, 1.3], vertical_alignment="center")
            hh1.markdown(f"### 📦 {t('নতুন স্টক', 'New stock')}")
            if c.is_admin:
                sdate = hh2.date_input(t("তারিখ", "Date"), value=_date.fromisoformat(sv.today()),
                                       key=ui.fkey("si_", "date"), max_value=_date.fromisoformat(sv.today()),
                                       label_visibility="collapsed").isoformat()
            else:
                sdate = sv.today()
                hh2.markdown(f"<div style='text-align:right;font-weight:600'>{ui.date_label(sdate, with_day=True)}</div>",
                             unsafe_allow_html=True)
            if sdate != sv.today():
                st.warning(t(f"এই স্টক {ui.date_label(sdate, with_day=True)} তারিখে সেভ হবে (আগের দিনের)।",
                             f"This stock will be saved for {ui.date_label(sdate, with_day=True)} (an earlier day)."))

            with st.container(height=480, border=False):
                if not cart:
                    ui.empty_state("📦", t("যে মাল এসেছে, বাম দিক থেকে সেটা চাপুন", "Tap the products that arrived, on the left"))
                for it in list(cart):
                    def setq(v, it=it):
                        it["qty"] = v

                    def setp(v, it=it):
                        it["price"] = v

                    def setn(v, it=it):
                        it["note"] = v

                    def rm(it=it):
                        cart.remove(it)
                    name = it["name"][len(it["cat"]):].strip() if it["cat"] and it["name"].startswith(it["cat"]) else it["name"]
                    hint = (t(f"শেষ কেনা দাম {money(it['last'])}", f"Last cost {money(it['last'])}")
                            if it.get("last") and c.is_admin else "")
                    ui.line_row(it["uid"], it["cat"], name, "", it["qty"], it["price"], it.get("note", ""), False, 0, True,
                                on_qty=setq, on_price=setp, on_note=setn, on_issue=lambda v: None,
                                on_remove=rm, show_issue=False, price_label=t("কেনা দাম", "Cost"), check_low=False,
                                sub=hint)
            total = sum(sv.num(i["qty"]) * sv.num(i["price"]) for i in cart)
            n_items = sum(sv.num(i["qty"]) for i in cart)
            with st.container(key="bill_foot"):
                f1, f2 = st.columns([1, 1.3], vertical_alignment="center")
                f1.markdown(f"<div class='nm-muted'>{t('মোট', 'Total')} ({ui.qty(n_items)}{t('টি পণ্য', ' items')})</div>"
                            f"<div class='nm-total'>{money(total)}</div>", unsafe_allow_html=True)
                note = f2.text_input(t("নোট (ঐচ্ছিক)", "Note (optional)"), key=ui.fkey("si_", "note"),
                                     placeholder=t("যেমন: ওয়ালটন ডিলার থেকে", "e.g. from the Walton dealer"))
            if st.button(t("✅ স্টক সেভ করুন", "✅ Save stock"), type="primary", width="stretch", key="si_save"):
                if not cart:
                    st.error(t("কোনো পণ্য নেই।", "No items."))
                elif any(sv.num(i["price"]) <= 0 for i in cart):
                    st.error(t("সব পণ্যের কেনা দাম লিখুন।", "Enter the cost of every item."))
                else:
                    try:
                        sv.save_purchase(c, st.session_state.setdefault("si_docid", sv.new_id("K")),
                                         [{"id": i["id"], "name": i["name"], "qty": i["qty"], "price": i["price"],
                                           "note": i.get("note", "")} for i in cart],
                                         None, 0, "", note, date=sdate)
                    except Exception:
                        ui.save_failed_msg()
                        return
                    for k in ("si_cart", "si_docid"):
                        st.session_state.pop(k, None)
                    st.session_state["_round_si_"] = st.session_state.get("_round_si_", 0) + 1
                    ui.flash("ok", t(f"✅ স্টক সেভ হয়েছে — {ui.qty(n_items)}টি পণ্য", f"✅ Stock saved — {int(n_items)} items"))
                    st.rerun()
        _today_list(c)


def _today_list(c):
    """What came in today (to check)."""
    p, items = sv.purchases(c)
    d = sv.today()
    p = p[(p["date"] == d) & (p["total"] > 0)] if len(p) else p
    if not len(p):
        return
    its = items[items["purchase_id"].isin(set(p["id"]))] if len(items) else items
    with st.expander(t(f"আজ যা স্টক ইন হয়েছে — {ui.qty(its['qty'].sum())}টি পণ্য",
                       f"Stock in today — {int(its['qty'].sum())} items"), expanded=False):
        for _, x in its.iterrows():
            cost = f" · {money(x['unit_cost'])}" if c.is_admin else ""
            note = f" · <span class='nm-muted'>{x['note']}</span>" if str(x.get("note", "") or "").strip() else ""
            st.markdown(f"{ui.qty(x['qty'])} × {x['product_name']}{cost}{note}", unsafe_allow_html=True)
