import argparse

class ServerArguments:
    def __init__(self):
        self.parser = argparse.ArgumentParser()
        self.parser.add_argument('--port', default=6379, type=int)
        self.parser.add_argument('--replicaof', default=None, type=str)
        self.args = self._parse_args()

    def _parse_args(self):
        return self.parser.parse_args()

    @property
    def port(self):
        return self.args.port

    @property
    def replicaof(self):
        return self.args.replicaof