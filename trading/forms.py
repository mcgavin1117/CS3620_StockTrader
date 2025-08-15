from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

User = get_user_model()

STARTING_CASH_CHOICES = [
    ("1000.00", "$1,000"),
    ("10000.00", "$10,000"),
    ("25000.00", "$25,000"),
    ("50000.00", "$50,000"),
    ("100000.00", "$100,000"),
    ("250000.00", "$250,000"),
    ("1000000.00", "$1,000,000"),
]

class BuySellForm(forms.Form):
    symbol = forms.CharField(max_length=10, label="Symbol")
    quantity = forms.IntegerField(min_value=1, label="Quantity")
    side = forms.ChoiceField(choices=[('BUY','Buy'), ('SELL','Sell')], initial='BUY', widget=forms.RadioSelect)

class SignupForm(UserCreationForm):
    starting_cash = forms.ChoiceField(
        choices=STARTING_CASH_CHOICES,
        initial="100000.00",
        label="Starting Cash (virtual)"
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)
