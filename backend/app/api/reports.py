from flask import Blueprint, current_app, session

from ..application import access
from ..application.errors import ApplicationError
from ..application.report_creators import ReportCreator
from .security import api_database, require_session_configuration
from .validation import integer_field, iso_date, query


reports_api = Blueprint("reports", __name__, url_prefix="/reports")
FILTERS = {"from": iso_date, "to": iso_date, "carId": integer_field(1, access.MAX_SQLITE_ID, from_query=True)}


def generate(creator: ReportCreator):
    require_session_configuration()
    if "user_id" not in session:
        access.require_active(None)
    api_database()
    try:
        return creator.generate(session["user_id"], query(FILTERS))
    except ApplicationError as error:
        if error.code == "authentication_required":
            session.clear()
        raise


@reports_api.get("/occupancy")
def occupancy():
    return generate(current_app.extensions["occupancy_report_creator"])


@reports_api.get("/finance")
def finance():
    return generate(current_app.extensions["finance_report_creator"])
