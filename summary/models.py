from django.db import models


class Buildings(models.Model):
    branch = models.CharField(max_length=32)
    building_id = models.IntegerField()
    d_day_id = models.DateField()
    build_code = models.CharField(max_length=50)
    full_address = models.CharField(max_length=255)

    class Meta:
        unique_together = ("building_id", "d_day_id")
        indexes = [models.Index(fields=["branch", "-d_day_id", "id"])]


class BuildingEvent(models.Model):
    branch = models.CharField(max_length=32)
    building = models.ForeignKey(Buildings, on_delete=models.PROTECT)
    d_day_id = models.DateField()

    class Meta:
        abstract = True


class Anomaly(BuildingEvent):
    type_id = models.IntegerField()
    is_active = models.BooleanField()


class Distrust(BuildingEvent):
    pass
