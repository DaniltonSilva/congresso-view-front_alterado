from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group

ROLES = [
    "avaliador",
    "lider_area",
    "admin_evento",
    "aluno",
    "pesquisador",
    "empresa",
]

class Command(BaseCommand):
    help = "Cria grupos (papéis) padrão"

    def handle(self, *args, **kwargs):
        created_any = False
        for name in ROLES:
            grp, created = Group.objects.get_or_create(name=name)
            if created:
                self.stdout.write(self.style.SUCCESS(f"Grupo criado: {name}"))
                created_any = True
        if not created_any:
            self.stdout.write("Nenhum grupo novo criado (já existiam).")