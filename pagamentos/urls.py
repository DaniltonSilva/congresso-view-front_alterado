from django.urls import path
from .views import submeter_pagamento

urlpatterns = [
    path('submeter/', submeter_pagamento, name='submeter_pagamento'),
]
