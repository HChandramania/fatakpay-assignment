"""Community Cloud entrypoint with explicit, public-weight-only provisioning."""
import os
import runpy
import streamlit as st


def enabled():
    setting=os.environ.get('APP_PROVISION_PUBLIC_MODELS','')
    if not setting:
        try:setting=str(st.secrets.get('APP_PROVISION_PUBLIC_MODELS','false'))
        except (FileNotFoundError,st.errors.StreamlitSecretNotFoundError):setting='false'
    return setting.casefold()=='true'


@st.cache_resource(show_spinner=False)
def provision_public_weights():
    # No upload or conversation is read here. Never download private fitted artifacts.
    from scripts.setup_final_models import main
    main()
    return True


if enabled():
    with st.spinner('Provisioning public pretrained models. This can take several minutes on first start.'):
        try:provision_public_weights()
        except (OSError,ValueError,RuntimeError,ImportError):
            st.error('Public model provisioning failed. Inspect host resources and setup; ML is unavailable.')
            st.stop()
runpy.run_path('app.py',run_name='__main__')
