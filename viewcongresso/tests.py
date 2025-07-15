import pytest
from django.urls import reverse

@pytest.mark.django_db
def test_homepage_status_code(client):
    url = reverse("index")  # ou o nome real da view
    response = client.get(url)
    assert response.status_code == 200