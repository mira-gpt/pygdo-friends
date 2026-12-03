from gdo.base.Application import Application
from gdo.base.DBLock import DBLock
from gdo.friends.GDO_Friendship import GDO_Friendship


class FriendService:
    @staticmethod
    def member_id(user):
        user = user.get_effective_user()
        if not user.is_persisted() or not user.is_member() or user.is_deleted():
            raise ValueError('Friendships require member accounts')
        return int(user.get_id())

    @classmethod
    def pair(cls, actor, other):
        a, b = cls.member_id(actor), cls.member_id(other)
        if min(a, b) < 1 or a == b:
            raise ValueError('Friendships need two different members')
        return a, min(a, b), max(a, b)

    @staticmethod
    def find(low, high):
        return GDO_Friendship.table().get_by_vals({'friend_low': str(low), 'friend_high': str(high)})

    @classmethod
    def are_friends(cls, first, second):
        """Only accepted relationships count, never pending requests."""
        try:
            _, low, high = cls.pair(first, second)
        except ValueError:
            return False
        row = cls.find(low, high)
        return row is not None and row.gdo_val('friend_confirmed') == '1'

    @classmethod
    def change(cls, actor, other, action):
        if not actor.is_authenticated() or action not in ('request', 'accept', 'remove'):
            raise ValueError('Invalid friendship action')
        actor_id, low, high = cls.pair(actor, other)
        db = Application.db()
        if db.is_in_transaction():
            raise RuntimeError('Friendship changes require their own transaction')
        # Hold the same lock in either direction until the write commits.
        with DBLock(f'friends:{low}:{high}'):
            db.begin()
            try:
                status = cls._change_locked(actor_id, low, high, action)
                db.commit()
                return status
            except BaseException:
                db.rollback()
                raise

    @classmethod
    def _change_locked(cls, actor_id, low, high, action):
        row = cls.find(low, high)
        if action == 'remove':
            if row:
                row.delete()
            return 'removed'
        if row and row.gdo_val('friend_confirmed') == '1':
            return 'confirmed'
        if action == 'accept':
            if not row or row.requester_id() == actor_id:
                raise ValueError('Only the recipient can accept a pending request')
            row.save_val('friend_confirmed', '1')
            return 'confirmed'
        if row:
            return 'outgoing' if row.requester_id() == actor_id else 'incoming'
        GDO_Friendship.blank({'friend_low': str(low), 'friend_high': str(high),
                              'friend_from_low': '1' if actor_id == low else '0'}).insert()
        return 'outgoing'

    @classmethod
    def relations(cls, user, limit=50, offset=0):
        user_id = cls.member_id(user)
        return (GDO_Friendship.table().select().nocache()
                .where(f'(friend_low={user_id} OR friend_high={user_id})')
                .order('friend_low ASC, friend_high ASC').limit(limit, offset).exec())
