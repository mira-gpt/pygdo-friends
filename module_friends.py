from gdo.base.GDO_Module import GDO_Module
from gdo.friends.GDO_Friendship import GDO_Friendship


class module_friends(GDO_Module):
    def gdo_dependencies(self):
        return ['user', 'form', 'message', 'table']

    def gdo_classes(self):
        return [GDO_Friendship]

    def gdo_main_method_name(self):
        return 'overview'
