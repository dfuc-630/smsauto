from django.db import models
from django.contrib.auth.models import User, Group


# from django.db.models.signals import post_save
# from django.dispatch import receiver
# from avtutils.models import UploadFile
# from django.utils import timezone


class People(models.Model):
    name = models.CharField(max_length=100, db_index=True)
    short_name = models.CharField(max_length=100, blank=True, null=True, db_index=True)

    phone = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    email = models.CharField(max_length=50, db_index=True, null=True, blank=True)

    ic = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    language = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    zalo = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    messenger = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    whapapps = models.CharField(max_length=30, db_index=True, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        # ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["name", "phone"], name="unique_people")]

    def __str__(self):
        return f'{self.name}-{self.phone}'


class PeopleRls(models.Model):
    from_person = models.ForeignKey(
        People, on_delete=models.RESTRICT, null=True, blank=True, related_name='from_person')
    to_person = models.ForeignKey(People, on_delete=models.RESTRICT, null=True, blank=True, related_name='to_person')

    type = models.CharField(max_length=30, blank=True, null=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)


class Customer(models.Model):
    owner = models.ManyToManyField(User, blank=True, db_index=True)
    contact_file = models.ManyToManyField('contact.ContactFile', blank=True, db_index=True)

    man = models.ForeignKey(People, on_delete=models.RESTRICT, null=True, blank=True)
    contact = models.OneToOneField('contact.contact', on_delete=models.RESTRICT, null=True, blank=True)
    main_contact = models.BooleanField(default=False, db_index=True)

    # contact = models.ForeignKey(User, on_delete=models.RESTRICT, null=True, blank=True)
    title = models.CharField(max_length=20, db_index=True, null=True, blank=True)
    name = models.CharField(max_length=100, db_index=True)
    short_name = models.CharField(max_length=100, blank=True, null=True, db_index=True)

    phone = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    phone_carrier = models.CharField(max_length=50, null=True, blank=True, db_index=True)

    email = models.CharField(max_length=50, db_index=True, null=True, blank=True)

    property = models.CharField(max_length=50, db_index=True, null=True, blank=True)
    resident_role = models.CharField(max_length=20, db_index=True, null=True, blank=True)

    valid = models.BooleanField(default=False, db_index=True)  # is it a valid customer

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        pass
        # ordering = ["-updated_at"]
        # constraints = [models.UniqueConstraint(fields=["name", "phone"], name="unique_customer")]

    def save(self, *args, **kwargs):
        if self.contact:
            self.valid = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.phone}"


class PhoneTag(models.Model):
    name = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    slug = models.CharField(max_length=30, unique=True)

    category = models.CharField(max_length=30, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    def save(self, *args, **kwargs):
        update_fields = kwargs.get('update_fields')
        if self.slug and not self.slug.islower():
            self.slug = self.slug.lower()
            if update_fields:
                update_fields.append('slug')
        if self.slug and not self.name:
            self.name = self.slug
            if update_fields:
                update_fields.append('name')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.category}:{self.name if self.name else self.slug}"


class PhoneNumber(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.RESTRICT, db_index=True)

    phone = models.CharField(max_length=30, db_index=True, null=True, blank=True)
    full_number = models.CharField(max_length=20, db_index=True, null=True, blank=True)
    phone_carrier = models.CharField(max_length=50, null=True, blank=True, db_index=True)

    error = models.CharField(max_length=50, null=True, blank=True, db_index=True)

    tags = models.ManyToManyField(PhoneTag, db_index=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["customer", "full_number"], name="unique_phone_customer")]

    def __str__(self):
        return f'{self.phone}'

class EmailAddress(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.RESTRICT, db_index=True)
    email_name = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    email = models.CharField(max_length=50, db_index=True, null=True, blank=True)
    error = models.CharField(max_length=50, null=True, blank=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["customer", "email"], name="unique_email_customer")]


# class PropertyProject(models.Model):
#     pass


class Property(models.Model):
    # property_project = models.ForeignKey(PropertyProject, on_delete=models.RESTRICT, null=True, blank=True)
    building_project = models.CharField(max_length=50, blank=True, null=True, db_index=True)

    property_type = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    apartment_code = models.CharField(max_length=10, blank=True, null=True, db_index=True)
    floor = models.CharField(max_length=10, blank=True, null=True, db_index=True)
    building = models.CharField(max_length=10, blank=True, null=True, db_index=True)

    house_address = models.CharField(max_length=100, blank=True, null=True, verbose_name="Địa chỉ nhà", db_index=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)


class CustomerPropertyRls(models.Model):
    property = models.ForeignKey(Property, on_delete=models.RESTRICT, db_index=True)
    customer = models.ForeignKey(Customer, on_delete=models.RESTRICT, db_index=True)

    type = models.CharField(max_length=30, blank=True, null=True, db_index=True)
    expired_date = models.DateTimeField(db_index=True, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        index_together = [
            ['customer', 'property'],  # creates a composite index
        ]
        # constraints = [models.UniqueConstraint(fields=["name", "phone"], name="unique_customer")]


class ContactFileHeader(models.Model):
    header = models.CharField(max_length=100, db_index=True)
    header_full = models.TextField(default='', null=True, blank=True)
    header_hash = models.CharField(max_length=255, null=True, blank=True, db_index=True, default='')
    key = models.CharField(max_length=100, db_index=True)

    verified = models.BooleanField(default=False, db_index=True)


class CustomerPhoneTranslate(models.Model):
    pic = models.ForeignKey(User, on_delete=models.RESTRICT, null=True, blank=True)

    first_tag = models.CharField(max_length=30, db_index=True)
    # tag_order = models.TextField(default='', null=True, blank=True)  # set tag order by this
    # tag_ignore = models.TextField(default='', null=True, blank=True)  # ignore these tag

    # main = models.BooleanField(default=False, db_index=True)

    update_tag = models.BooleanField(default=True, db_index=True)

    processed = models.BooleanField(default=False, db_index=True)
    has_error = models.BooleanField(default=False, db_index=True)
    error = models.TextField(default='', null=True, blank=True)  # ignore these tag

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    # def save(self, *args, **kwargs):
    #     super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.first_tag}'
