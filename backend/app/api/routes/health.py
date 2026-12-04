from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health(request: Request) -> dict[str, object]:
    catalog = request.app.state.catalog
    return {
        "status": "ok",
        "product": "Metamorphosis AI",
        "catalog_skills": len(catalog.skills),
    }
