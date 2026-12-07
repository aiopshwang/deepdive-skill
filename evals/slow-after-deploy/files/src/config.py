"""base.yaml 위에 overrides/<환경>.yaml 을 덮어 읽는다."""
import os


def load(read_yaml, env):
    conf = read_yaml(os.path.join("config", "base.yaml"))
    path = os.path.join("config", "overrides", env + ".yaml")
    if os.path.isfile(path):
        deep_update(conf, read_yaml(path))
    return conf


def deep_update(base, over):
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            deep_update(base[key], value)
        else:
            base[key] = value
