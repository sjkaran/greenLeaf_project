"""Input validation and access-control helpers."""
import math
from datetime import date, datetime
from functools import wraps

from flask import abort, flash, redirect, session, url_for


class ValidationError(ValueError):
    """Raised when user input is wrong. The message is shown to the user."""


def clean_text(value, field, max_length=100):
    value = (value or "").strip()
    if not value:
        raise ValidationError(f"{field} is required.")
    if len(value) > max_length:
        raise ValidationError(f"{field} must be at most {max_length} characters.")
    return value


def to_int(value, field, minimum=0, maximum=1_000_000):
    try:
        number = int(str(value).strip())
    except ValueError:
        raise ValidationError(f"{field} must be a whole number.")
    if number < minimum:
        raise ValidationError(f"{field} cannot be less than {minimum}.")
    if number > maximum:
        raise ValidationError(f"{field} cannot be more than {maximum}.")
    return number


def to_float(value, field, minimum=0.0, maximum=1_000_000.0):
    try:
        number = float(str(value).strip())
    except ValueError:
        raise ValidationError(f"{field} must be a number.")
    if not math.isfinite(number):
        raise ValidationError(f"{field} must be a number.")
    if number < minimum:
        raise ValidationError(f"{field} cannot be less than {minimum:g}.")
    if number > maximum:
        raise ValidationError(f"{field} cannot be more than {maximum:g}.")
    return number


def to_date(value, field, required=False):
    """Return 'YYYY-MM-DD', or None when the field is empty and optional."""
    value = (value or "").strip()
    if not value:
        if required:
            raise ValidationError(f"{field} is required.")
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValidationError(f"{field} must be a real date in YYYY-MM-DD format.")


def date_range(start, end, default_start):
    start = to_date(start, "Start date") or default_start.isoformat()
    end = to_date(end, "End date") or date.today().isoformat()
    if start > end:
        raise ValidationError("Start date cannot be after end date.")
    return start, end


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped
