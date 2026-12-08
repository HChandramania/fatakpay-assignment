from pathlib import Path
from streamlit.testing.v1 import AppTest


def test_cloud_entrypoint_does_not_download_without_explicit_setting(monkeypatch):
    import scripts.setup_final_models as setup
    monkeypatch.setattr(setup,'main',lambda:(_ for _ in ()).throw(AssertionError('unexpected download')))
    monkeypatch.setenv('APP_PROVISION_PUBLIC_MODELS','false')
    app=AppTest.from_file(Path('cloud_app.py').resolve(),default_timeout=40).run()
    assert not app.exception
    assert app.title[0].value=='Collection Review'


def test_cloud_explicit_public_provisioning_before_app(monkeypatch):
    import scripts.setup_final_models as setup
    import streamlit as st
    st.cache_resource.clear()
    called=[]
    monkeypatch.setattr(setup,'main',lambda:called.append('public resources only'))
    monkeypatch.setenv('APP_PROVISION_PUBLIC_MODELS','true')
    app=AppTest.from_file(Path('cloud_app.py').resolve(),default_timeout=40).run()
    assert not app.exception and called==['public resources only']
    assert app.title[0].value=='Collection Review'
    st.cache_resource.clear()
