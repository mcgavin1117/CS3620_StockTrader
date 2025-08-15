from decimal import Decimal
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()
DEC = lambda x: Decimal(str(x))

class Account(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    cash = models.DecimalField(max_digits=16, decimal_places=2, default=DEC(100000))
    realized_pl = models.DecimalField(max_digits=16, decimal_places=2, default=DEC(0))

    def __str__(self):
        who = self.user.username if self.user else "UNASSIGNED"
        return f"Account({who}, cash=${self.cash}, realized=${self.realized_pl})"

class Position(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    symbol = models.CharField(max_length=10)
    quantity = models.PositiveIntegerField(default=0)
    avg_cost = models.DecimalField(max_digits=12, decimal_places=4, default=DEC(0))

    class Meta:
        unique_together = ("user", "symbol")

    def __str__(self):
        who = self.user.username if self.user else "UNASSIGNED"
        return f"{who}:{self.symbol} x {self.quantity} @ {self.avg_cost}"

class Trade(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    SIDE_CHOICES = [('BUY', 'Buy'), ('SELL', 'Sell')]
    created_at = models.DateTimeField(auto_now_add=True)
    symbol = models.CharField(max_length=10)
    side = models.CharField(max_length=4, choices=SIDE_CHOICES)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=12, decimal_places=4)

    def __str__(self):
        who = self.user.username if self.user else "UNASSIGNED"
        return f"{self.created_at:%Y-%m-%d %H:%M} {who} {self.side} {self.quantity} {self.symbol} @ {self.price}"
