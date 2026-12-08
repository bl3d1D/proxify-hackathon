"""Errors the API turns into HTTP responses.

These are expected failures, such as a missing profile. Unexpected exceptions
are not caught here, so a programming error still surfaces.
"""


class AppError(Exception):
    status_code = 400
    detail = "Request failed."


class ProfileNotFound(AppError):
    status_code = 404
    detail = "Profile not found."


class ProfileSkillNotFound(AppError):
    status_code = 404
    detail = "Skill entry not found on this profile."


class UnknownCatalogSkill(AppError):
    status_code = 422

    def __init__(self, skill_id: int) -> None:
        self.detail = f"Skill {skill_id} is not in the catalog."
        super().__init__(self.detail)


class DuplicateProfileSkill(AppError):
    status_code = 409
    detail = "That skill is already on the profile."


class NotAuthenticated(AppError):
    status_code = 401
    detail = "Sign in to continue."


class InvalidCredentials(AppError):
    status_code = 401
    detail = "Email or password is wrong."


class EmailTaken(AppError):
    status_code = 409
    detail = "An account with that email already exists."


class CurrentPasswordRequired(AppError):
    status_code = 422
    detail = "Enter your current password to change the email or the password."


class CurrentPasswordWrong(AppError):
    status_code = 401
    detail = "Current password is wrong."


class GoalNotFound(AppError):
    status_code = 404
    detail = "Goal not found."


class GapAnalysisNotFound(AppError):
    status_code = 404
    detail = "Gap analysis not found."


class GapSkillNotListed(AppError):
    status_code = 404
    detail = "That skill is not in this gap."


class GoalSkillInvalid(AppError):
    status_code = 422

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class PathNotFound(AppError):
    status_code = 404
    detail = "Learning path not found."


class StepNotFound(AppError):
    status_code = 404
    detail = "Learning step not found."


class PathEmpty(AppError):
    status_code = 422
    detail = "This goal has nothing left to schedule."


class PathOrderInvalid(AppError):
    status_code = 422

    def __init__(self, name: str) -> None:
        self.detail = f"The path put {name} before the skill it depends on."
        super().__init__(self.detail)


class PrerequisiteOpen(AppError):
    status_code = 409

    def __init__(self, name: str) -> None:
        self.detail = f"Finish {name} first."
        super().__init__(self.detail)


class StepClosed(AppError):
    status_code = 409

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class PathFinished(AppError):
    status_code = 404
    detail = "This path is finished."


class LessonLocked(AppError):
    status_code = 409
    detail = "Finish the previous lesson first."


class LessonInvalid(AppError):
    status_code = 422

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class NoteNotFound(AppError):
    status_code = 404
    detail = "Note not found."


class CatalogError(Exception):
    """The copied skill file is not a usable tree. Startup stops."""
