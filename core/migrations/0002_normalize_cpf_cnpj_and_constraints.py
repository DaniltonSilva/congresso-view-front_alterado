# core/migrations/0002_normalize_cpf_cnpj_and_constraints.py
from django.db import migrations, models
from django.db.models import Value, F
from django.db.models.functions import Replace
import re


def normalize_cpfs_cnpjs(apps, schema_editor):
    PessoaFisica = apps.get_model("core", "PessoaFisica")
    PessoaJuridica = apps.get_model("core", "PessoaJuridica")

    def digits_only(s: str) -> str:
        return re.sub(r"\D+", "", s or "")

    # --- Normaliza CPFs
    dups = {}
    for pf in PessoaFisica.objects.all().only("id", "cpf"):
        normalized = digits_only(pf.cpf)
        if normalized and normalized != pf.cpf:
            pf.cpf = normalized
            pf.save(update_fields=["cpf"])
        if normalized:
            dups.setdefault(normalized, []).append(pf.id)

    duplicated_cpfs = {k: v for k, v in dups.items() if len(v) > 1}

    # --- Normaliza CNPJs
    dups = {}
    for pj in PessoaJuridica.objects.all().only("id", "cnpj"):
        normalized = digits_only(pj.cnpj)
        if normalized and normalized != pj.cnpj:
            pj.cnpj = normalized
            pj.save(update_fields=["cnpj"])
        if normalized:
            dups.setdefault(normalized, []).append(pj.id)

    duplicated_cnpjs = {k: v for k, v in dups.items() if len(v) > 1}

    if duplicated_cpfs or duplicated_cnpjs:
        msg_lines = ["Foram encontrados **duplicados após normalização**:"]
        if duplicated_cpfs:
            msg_lines.append(f" - CPFs duplicados: {duplicated_cpfs}")
        if duplicated_cnpjs:
            msg_lines.append(f" - CNPJs duplicados: {duplicated_cnpjs}")
        msg_lines.append(
            "Ajuste os registros apontados e rode novamente a migração."
        )
        raise RuntimeError("\n".join(msg_lines))


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(normalize_cpfs_cnpjs, migrations.RunPython.noop),

        # Unicidade funcional para CPF: remove '.' e '-' no índice
        migrations.AddConstraint(
            model_name="pessoafisica",
            constraint=models.UniqueConstraint(
                Replace(
                    Replace(F("cpf"), Value("."), Value("")),
                    Value("-"),
                    Value(""),
                ),
                name="uniq_pf_cpf_digits",
            ),
        ),

        # Unicidade funcional para CNPJ: remove '.', '-', '/' no índice
        migrations.AddConstraint(
            model_name="pessoajuridica",
            constraint=models.UniqueConstraint(
                Replace(
                    Replace(
                        Replace(F("cnpj"), Value("."), Value("")),
                        Value("-"),
                        Value(""),
                    ),
                    Value("/"),
                    Value(""),
                ),
                name="uniq_pj_cnpj_digits",
            ),
        ),
    ]
