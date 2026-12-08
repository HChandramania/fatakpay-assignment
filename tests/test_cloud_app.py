from pathlib import Path
from streamlit.testing.v1 import AppTest
import pytest


@pytest.mark.parametrize('setting',['false','true'])
def test_cloud_startup_is_lazy_even_when_public_downloads_authorized(monkeypatch,setting):
    import scripts.setup_final_models as setup
    monkeypatch.setattr(setup,'main',lambda:(_ for _ in ()).throw(AssertionError('unexpected eager download')))
    monkeypatch.setenv('APP_PROVISION_PUBLIC_MODELS',setting)
    app=AppTest.from_file(Path('cloud_app.py').resolve(),default_timeout=40).run()
    assert not app.exception
    assert app.title[0].value=='Collection Review'
    assert app.selectbox(key='approach').value=='Compare selected Phase 10'
    assert app.selectbox(key='approach').options==['Compare selected Phase 10','Regex','Machine learning','LLM']
