from reelbot.discovery import FUNNY_CATEGORIES, discover_funny_videos, search_commons
from reelbot.rights import assess_license


class FakeResponse:
    def raise_for_status(self):
        pass

    def json(self):
        return {"query": {"pages": {
            "1": {"title": "File:funny.webm", "imageinfo": [{
                "url": "https://upload.wikimedia.org/example.webm",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:funny.webm",
                "mime": "video/webm",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY 4.0"},
                    "LicenseUrl": {"value": "https://creativecommons.org/licenses/by/4.0/"},
                    "Artist": {"value": "Example creator"}
                }
            }]},
            "2": {"title": "File:photo.jpg", "imageinfo": [{
                "url": "https://upload.wikimedia.org/example.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:photo.jpg",
                "mime": "image/jpeg", "extmetadata": {}
            }]}
        }}}


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return FakeResponse()


def test_all_eight_requested_categories_exist():
    assert len(FUNNY_CATEGORIES) == 8


def test_discovery_returns_only_video_and_marks_review_required():
    result = discover_funny_videos(["animals_and_pets"], 3, session=FakeSession())
    assert result["results_count"] == 1
    item = result["items"][0]
    assert item["review_required"] is True
    assert item["download_allowed_by_this_app"] is False
    assert item["rights"]["status"] == "eligible_for_human_review"
    assert item["rights"]["audio_rights_verified"] is False
    assert item["category"] == "animals_and_pets"


def test_search_uses_commons_file_namespace_and_video_filter():
    session = FakeSession()
    search_commons("funny cat", limit=7, session=session)
    args, kwargs = session.calls[0]
    params = kwargs["params"]
    assert params["generator"] == "search"
    assert params["gsrnamespace"] == 6
    assert params["gsrlimit"] == 7
    assert "filetype:video" in params["gsrsearch"]
    assert kwargs["timeout"] == 25


def test_invalid_category_is_rejected():
    try:
        discover_funny_videos(["not_a_category"], session=FakeSession())
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_nc_and_nd_are_rejected():
    assert assess_license("CC BY-NC 4.0")[0] == "rejected"
    assert assess_license("CC BY-ND 4.0")[0] == "rejected"


def test_unknown_or_missing_license_is_rejected():
    assert assess_license(None)[0] == "rejected"
    assert assess_license("All rights reserved")[0] == "rejected"
