from django.db import models


class MessageType(models.TextChoices):
    inbound = "inbound", "Inbound"
    outbound = "outbound", "Outbound"
