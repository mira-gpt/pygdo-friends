import os
import unittest
from unittest.mock import Mock, patch

from gdo.base.Application import Application
from gdo.base.Cache import Cache
from gdo.base.ModuleLoader import ModuleLoader
from gdo.base.Render import Mode
from gdo.form.GDT_Form import GDT_Form
from gdo.friends.FriendService import FriendService
from gdo.friends.GDO_Friendship import GDO_Friendship
from gdo.friends.method.overview import overview


def account(user_id, member=True, authenticated=True, deleted=False):
    user = Mock()
    user.is_persisted.return_value = True
    user.is_member.return_value = member
    user.is_authenticated.return_value = authenticated
    user.is_deleted.return_value = deleted
    user.get_id.return_value = str(user_id)
    user.get_effective_user.return_value = user
    return user


class FriendsTest(unittest.TestCase):
    def setUp(self):
        Cache.init()
        Application.mode(Mode.render_cli)

    def test_module_loads_without_diary_or_acl(self):
        friends = ModuleLoader().gdo_import('friends')
        self.assertEqual('friends', friends.get_name)
        self.assertEqual([GDO_Friendship], friends.gdo_classes())
        self.assertNotIn('diary', friends.gdo_dependencies())
        self.assertEqual([], friends.gdo_friendencies())

    def test_linked_users_share_a_pair_and_self_requests_are_rejected(self):
        actor, other, alias = account(7), account(2), account(9)
        alias.get_effective_user.return_value = actor
        self.assertEqual((7, 2, 7), FriendService.pair(alias, other))
        with self.assertRaises(ValueError):
            FriendService.pair(actor, alias)
        self.assertFalse(FriendService.are_friends(actor, account(2, deleted=True)))
        self.assertFalse(FriendService.are_friends(actor, account(3, member=False)))

    def test_requester_cannot_accept_and_cross_request_is_not_acceptance(self):
        row = Mock()
        row.gdo_val.return_value = '0'
        row.requester_id.return_value = 7
        with patch.object(FriendService, 'find', return_value=row):
            with self.assertRaises(ValueError):
                FriendService._change_locked(7, 2, 7, 'accept')
            self.assertEqual('incoming', FriendService._change_locked(2, 2, 7, 'request'))
            row.save_val.assert_not_called()
            self.assertEqual('confirmed', FriendService._change_locked(2, 2, 7, 'accept'))
            row.save_val.assert_called_once_with('friend_confirmed', '1')

    def test_web_form_has_csrf_and_get_cannot_mutate(self):
        view = overview()
        view._env_user = account(7)
        view.render_page = Mock()
        with patch.object(Application, 'IS_HTTP', True), patch.object(Application, 'header') as header, \
                patch.object(Application, 'get_request_method', return_value='GET'), \
                patch.object(view, 'gdo_submit_button', return_value=Mock()), \
                patch.object(FriendService, 'change') as change:
            form = GDT_Form()
            view.gdo_create_form(form)
            self.assertIsNotNone(form.get_field('csrf'))
            self.assertIs(view.render_page.return_value, view.gdo_execute())
            change.assert_not_called()
            header.assert_called_once_with('Cache-Control', 'private, no-store')
        self.assertFalse(view.gdo_in_channels())
        self.assertTrue(view.gdo_needs_authentication())


@unittest.skipUnless(os.environ.get('FRIENDS_MYSQL_TEMP_TEST') == '1', 'requires isolated MySQL test config')
class FriendsMySQLTest(unittest.TestCase):
    def test_friend_lifecycle_and_participant_scoped_listing(self):
        Application.init_test(os.getcwd())
        db = Application.db()
        if not db or Application.config('db.name') != 'pygdo_test':
            self.skipTest('isolated pygdo_test database unavailable')
        original = db.query
        with patch.object(db, 'query', side_effect=lambda sql, *args, **kwargs:
                          original(sql.replace('CREATE TABLE IF NOT EXISTS ', 'CREATE TEMPORARY TABLE ', 1),
                                   *args, **kwargs)):
            db.create_table(GDO_Friendship.table())
        self.addCleanup(original, 'DROP TEMPORARY TABLE IF EXISTS gdo_friendship')
        a, b, outsider = account(101), account(102), account(103)
        self.assertEqual('outgoing', FriendService.change(a, b, 'request'))
        self.assertEqual('outgoing', FriendService.change(a, b, 'request'))
        self.assertEqual('incoming', FriendService.change(b, a, 'request'))
        self.assertEqual(1, len(list(FriendService.relations(a))))
        self.assertEqual(1, len(list(FriendService.relations(b))))
        self.assertEqual([], list(FriendService.relations(outsider)))
        self.assertFalse(FriendService.are_friends(a, b))
        with self.assertRaises(ValueError):
            FriendService.change(a, b, 'accept')
        with self.assertRaises(ValueError):
            FriendService.change(outsider, a, 'accept')
        with self.assertRaises(ValueError):
            FriendService.change(account(102, authenticated=False), a, 'accept')
        self.assertEqual('confirmed', FriendService.change(b, a, 'accept'))
        self.assertTrue(FriendService.are_friends(a, b))
        self.assertTrue(FriendService.are_friends(b, a))
        self.assertEqual('removed', FriendService.change(a, b, 'remove'))
        self.assertFalse(FriendService.are_friends(a, b))
        self.assertEqual([], list(FriendService.relations(b)))
