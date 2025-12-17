# signals.py
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import People, Customer, PeopleRls, PhoneNumber
from apputils.telecom import denormalize_phone, normalize_phone


@receiver(pre_save, sender=Customer)
def find_matching_people(sender, instance, **kwargs):
    if not instance.man:
        man = People.objects.filter(name=instance.name, phone=instance.phone).first()
        if not man and not instance.phone:  # phone is empty => find people with same name
            man = People.objects.filter(name=instance.name).first()
            if not man:
                man = People.objects.create(name=instance.name, short_name=instance.short_name, phone=instance.phone,
                                            email=instance.email, )
        if not man:
            customer = Customer.objects.filter(phonenumber__full_number=denormalize_phone(instance.phone)).exclude(
                man__isnull=True).first()
            man = customer.man if customer and customer.man else None
            # man = People.objects.filter(
            #     customer__phone_number_set__full_number=denormalize_phone(instance.phone)).first()
        if not man:
            customer_phone_numbers = PhoneNumber.objects.filter(customer__id=instance.id)
            customer = Customer.objects.filter(phonenumber__in=customer_phone_numbers).exclude(
                man__isnull=True).first()
            man = customer.man if customer and customer.man else None
        if not man:
            man = People.objects.create(name=instance.name, short_name=instance.short_name, phone=instance.phone,
                                        email=instance.email, )
        if man:
            instance.man = man
