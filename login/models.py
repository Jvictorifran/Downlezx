from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    Modelo de usuário customizado.
    Recomendado pelo Django para permitir a adição de novos campos no futuro.
    """
    email = models.EmailField('endereço de email', unique=True)

    def __str__(self):
        return self.username
