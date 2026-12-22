from django.db import migrations


def add_categories(apps, schema_editor):
    Category = apps.get_model("expenses", "Category")
    categories = [
        ("Food", "expense"),
        ("Shopping", "expense"),
        ("Education", "expense"),
        ("Transportation", "expense"),
        ("Entertainment", "expense"),
        ("Health", "expense"),
        ("Bills", "expense"),
        ("Travel", "expense"),
        ("Others", "expense"),
        ("Salary", "income"),
        ("Scholarship", "income"),
        ("Business", "income"),
        ("Allowance", "income"),
        ("Other Income", "income"),
    ]
    Category.objects.using(schema_editor.connection.alias).bulk_create(
        [
            Category(name=name, transaction_type=transaction_type)
            for name, transaction_type in categories
        ]
    )


def remove_categories(apps, schema_editor):
    Category = apps.get_model("expenses", "Category")
    Category.objects.using(schema_editor.connection.alias).filter(
        name__in=[
            "Food",
            "Shopping",
            "Education",
            "Transportation",
            "Entertainment",
            "Health",
            "Bills",
            "Travel",
            "Others",
            "Salary",
            "Scholarship",
            "Business",
            "Allowance",
            "Other Income",
        ],
        transactions__isnull=True,
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("expenses", "0001_initial")]

    operations = [
        migrations.RunPython(add_categories, remove_categories),
    ]
