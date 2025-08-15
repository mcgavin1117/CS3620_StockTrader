from django.contrib import admin
from .models import Account, Position, Trade
admin.site.register(Account)
admin.site.register(Position)
admin.site.register(Trade)