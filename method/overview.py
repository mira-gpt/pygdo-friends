from html import escape

from gdo.base.Application import Application
from gdo.base.Trans import t
from gdo.base.util.href import href
from gdo.core.GDT_Container import GDT_Container
from gdo.core.GDT_Enum import GDT_Enum
from gdo.core.GDT_User import GDT_User
from gdo.form.MethodForm import MethodForm
from gdo.friends.FriendService import FriendService
from gdo.message.GDT_HTML import GDT_HTML
from gdo.table.GDT_PageNum import GDT_PageNum
from gdo.ui.GDT_Link import GDT_Link


class overview(MethodForm):
    PAGE_SIZE = 50

    def gdo_connectors(self):
        return 'web,bash,tcp'

    def gdo_in_channels(self):
        return False

    def gdo_transactional(self):
        # FriendService holds the pair lock until its own transaction commits.
        return False

    def gdo_parameters(self):
        return [GDT_PageNum('page').initial('1')]

    def gdo_create_form(self, form):
        form.add_fields(
            GDT_Enum('action').choices({key: 'friends_action_' + key
                                       for key in ('request', 'accept', 'remove')}).positional(),
            GDT_User('user').positional(),
        )
        super().gdo_create_form(form)

    def gdo_execute(self):
        if not self._env_user or not self._env_user.is_authenticated() or self._env_channel:
            return self.err('err_friends_members_only')
        if Application.IS_HTTP:
            Application.header('Cache-Control', 'private, no-store')
            if Application.get_request_method() != 'POST':
                return self.render_page()
        elif not self.param_val('action') and not self.param_val('user'):
            return self.render_page()
        return super().gdo_execute()

    def form_submitted(self):
        user = self.param_value('user')
        try:
            if not user:
                raise ValueError('Missing member')
            status = FriendService.change(self._env_user, user, self.param_val('action'))
        except ValueError:
            return self.err('err_friends_action')
        if Application.IS_HTTP:
            self.msg('friends_' + status)
            return self.render_page()
        return self.reply('friends_' + status)

    def render_page(self):
        try:
            actor_id = FriendService.member_id(self._env_user)
        except ValueError:
            return self.err('err_friends_members_only')
        number = max(1, int(self.param_val('page') or 1))
        rows = list(FriendService.relations(self._env_user, self.PAGE_SIZE + 1,
                                            (number - 1) * self.PAGE_SIZE))
        items = []
        for row in rows[:self.PAGE_SIZE]:
            field = 'friend_high' if int(row.gdo_val('friend_low')) == actor_id else 'friend_low'
            other = row.gdo_value(field)
            if not other or other.is_deleted():
                continue
            status = ('confirmed' if row.gdo_val('friend_confirmed') == '1'
                      else 'outgoing' if row.requester_id() == actor_id else 'incoming')
            items.append(f'<li>{escape(other.get_name_sid())}: {t("friends_" + status)}</li>')
        content = GDT_HTML().html('<ul>' + ''.join(items) + '</ul>' if items else f'<p>{t("friends_empty")}</p>')
        page = GDT_Container().vertical().add_field(content)
        for enabled, target, key in ((number > 1, number - 1, 'friends_previous'),
                                     (len(rows) > self.PAGE_SIZE, number + 1, 'friends_next')):
            if enabled:
                page.add_field(GDT_Link().href(href('friends', 'overview', f'&page={target}')).text(key))
        if Application.IS_HTTP:
            page.add_field(self.get_form())
        return page
