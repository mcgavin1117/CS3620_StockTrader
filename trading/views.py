from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login
from django.core.paginator import Paginator
import yfinance as yf

from .forms import BuySellForm, SignupForm
from .models import Trade, Account, Position

def _get_last_price(symbol: str):
    t = yf.Ticker(symbol)
    try:
        info = t.fast_info
        price = getattr(info, "last_price", None)
        if price is None:
            hist = t.history(period="5d", interval="1d")
            price = float(hist["Close"].dropna().iloc[-1])
        return round(float(price), 4)
    except Exception:
        return None

def _get_history(symbol: str, period="1mo", interval="1d"):
    try:
        df = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=False)
        df = df.dropna()
        labels = [d.strftime("%Y-%m-%d") for d in df.index.to_pydatetime()]
        closes = [round(float(x), 4) for x in df["Close"].tolist()]
        rows = [
            {
                "t": d.strftime("%Y-%m-%d"),
                "o": round(float(o), 4),
                "h": round(float(h), 4),
                "l": round(float(l), 4),
                "c": round(float(c), 4),
            }
            for d, o, h, l, c in zip(df.index.to_pydatetime(), df["Open"], df["High"], df["Low"], df["Close"])
        ]
        return labels, closes, rows
    except Exception:
        return [], [], []

def _get_account(user):
    acct, _ = Account.objects.get_or_create(user=user, defaults={"cash": Decimal("100000.00")})
    return acct

@transaction.atomic
def _execute_trade(user, symbol: str, side: str, qty: int) -> tuple[bool, str]:
    symbol = symbol.upper()
    price_f = _get_last_price(symbol)
    if price_f is None:
        return False, f"Could not fetch a price for {symbol}."
    price = Decimal(str(price_f))
    notional = price * Decimal(qty)
    acct = _get_account(user)
    pos, _ = Position.objects.get_or_create(user=user, symbol=symbol, defaults={"quantity": 0, "avg_cost": Decimal("0")})
    if side == "BUY":
        if acct.cash < notional:
            return False, f"Insufficient cash. Need ${notional}, have ${acct.cash}."
        total_cost = pos.avg_cost * Decimal(pos.quantity) + notional
        new_qty = pos.quantity + qty
        pos.avg_cost = (total_cost / Decimal(new_qty)).quantize(Decimal("0.0001"))
        pos.quantity = new_qty
        acct.cash -= notional
    elif side == "SELL":
        if pos.quantity < qty:
            return False, f"Insufficient shares. You have {pos.quantity} {symbol}."
        pos.quantity -= qty
        realized = (price - pos.avg_cost) * Decimal(qty)
        acct.cash += notional
        acct.realized_pl += realized.quantize(Decimal("0.01"))
        if pos.quantity == 0:
            pos.avg_cost = Decimal("0")
    else:
        return False, "Invalid side."
    pos.save()
    acct.save()
    Trade.objects.create(user=user, symbol=symbol, side=side, quantity=qty, price=price)
    return True, f"{side} {qty} {symbol} @ {price_f}"

@login_required
def home(request):
    symbol = request.GET.get("t", "") or ""
    lookup_price = _get_last_price(symbol.upper()) if symbol else None
    acct = _get_account(request.user)
    form = BuySellForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        sym = form.cleaned_data["symbol"].upper()
        qty = form.cleaned_data["quantity"]
        side = form.cleaned_data["side"]
        ok, msg = _execute_trade(request.user, sym, side, qty)
        if ok:
            messages.success(request, msg)
            return redirect("home")
        else:
            messages.error(request, msg)
    positions = []
    total_mkt_value = Decimal("0")
    for pos in Position.objects.filter(user=request.user).order_by("symbol"):
        last_f = _get_last_price(pos.symbol)
        last = Decimal(str(last_f)) if last_f is not None else None
        value = (last * Decimal(pos.quantity)).quantize(Decimal("0.01")) if (last and pos.quantity) else Decimal("0.00")
        unreal = ((last - pos.avg_cost) * Decimal(pos.quantity)).quantize(Decimal("0.01")) if (last and pos.quantity) else Decimal("0.00")
        total_mkt_value += value
        positions.append({
            "symbol": pos.symbol,
            "qty": pos.quantity,
            "avg": pos.avg_cost,
            "last": last_f,
            "value": value,
            "unrealized": unreal,
        })
    equity = (acct.cash + total_mkt_value).quantize(Decimal("0.01"))
    trades_qs = Trade.objects.filter(user=request.user).order_by("-created_at")
    paginator = Paginator(trades_qs, 10)
    page_number = request.GET.get("tpage", 1)
    trades_page = paginator.get_page(page_number)
    return render(request, "trading/home.html", {
        "ticker": symbol,
        "price": lookup_price,
        "form": form,
        "account": acct,
        "positions": positions,
        "total_value": total_mkt_value,
        "equity": equity,
        "trades_page": trades_page,
    })

@login_required
def price_history_api(request):
    symbol = request.GET.get("t", "AAPL").upper()
    period = request.GET.get("period", "1mo")
    interval = request.GET.get("interval", "1d")
    labels, closes, rows = _get_history(symbol, period=period, interval=interval)
    return JsonResponse({"symbol": symbol, "labels": labels, "closes": closes, "rows": rows})

@transaction.atomic
def signup(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            selected_cash = Decimal(form.cleaned_data["starting_cash"])
            Account.objects.create(user=user, cash=selected_cash, realized_pl=Decimal("0.00"))
            auth_login(request, user)
            return redirect("home")
    else:
        form = SignupForm()
    return render(request, "trading/signup.html", {"form": form})
