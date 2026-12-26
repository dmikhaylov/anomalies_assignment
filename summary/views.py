import re
from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, F, Q
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from .models import Buildings


def user_branch(user):
    branches = list(user.groups.values_list("name", flat=True))
    if len(branches) != 1:
        raise PermissionDenied
    return branches[0]


@login_required
def index(request):
    return render(request, "summary.html", {"branch": user_branch(request.user)})


def parse_month(value):
    if not re.fullmatch(r"[0-9]{2}\.[0-9]{4}", value):
        raise ValueError
    return datetime.strptime(value, "%m.%Y").date()


@require_POST
def rows(request, branch):
    if not request.user.is_authenticated or branch != user_branch(request.user):
        raise PermissionDenied

    params = request.POST
    try:
        first = parse_month(params["start_period"])
        last = parse_month(params["end_period"])
        draw = int(params["draw"])
        start = int(params["start"])
        length = int(params["length"])
    except (KeyError, ValueError):
        return HttpResponseBadRequest()

    if first > last or draw < 0 or start < 0 or length < -1:
        return HttpResponseBadRequest()

    buildings = Buildings.objects.filter(branch=branch)
    filtered = buildings.filter(d_day_id__range=(first, last))
    active_anomalies = Q(
        anomaly__branch=branch,
        anomaly__d_day_id=F("d_day_id"),
        anomaly__is_active=True,
    )
    distrusts = Q(distrust__branch=branch, distrust__d_day_id=F("d_day_id"))

    page = filtered.order_by("-d_day_id", "id").annotate(
        anomalies=Count("anomaly", filter=active_anomalies, distinct=True),
        distrusts=Count("distrust", filter=distrusts, distinct=True),
    ).values("build_code", "full_address", "d_day_id", "anomalies", "distrusts")
    end = None if length == -1 else start + length

    return JsonResponse({
        "draw": draw,
        "recordsTotal": buildings.count(),
        "recordsFiltered": filtered.count(),
        "data": list(page[start:end]),
    })
