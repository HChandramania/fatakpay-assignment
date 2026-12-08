"""Provision only selected public model files; never reads conversations or loads weights."""
import os
from src.model_resources import provision


def main():
    env={k:v for k,v in os.environ.items() if k.startswith('APP_')}
    env['APP_PROVISION_PUBLIC_MODELS']='true'
    provision('toxicity',env)
    provision('nli',env)
    print('Selected public model files provisioned. No conversations read or transmitted.')


if __name__=='__main__':main()
