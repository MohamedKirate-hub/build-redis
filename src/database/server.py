class ServerMetaData:
    def __init__(self, role):
        if role is None:
            self.role = "master"
        else:
            self.role = "slave"
