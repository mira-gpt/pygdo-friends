# PyGDO Friends

An optional module for mutual friendships. It does not change diary visibility,
profile settings, or access to anything else.

Install the module through the PyGDO module installer. Signed-in members can
open `friends.overview` to see their own friends and incoming/outgoing
requests, or to request, accept, decline, cancel, or remove a friendship.
Decline and cancel both use **Remove**. Only the recipient can accept a pending
request. Repeated and crossed requests do not create duplicates or accept
automatically. There are no notifications in this version.

In a private Bash or TCP session use `friends.overview request <user>`,
`friends.overview accept <user>`, or `friends.overview remove <user>`.
The command without an action lists your relationships. Web changes use a
POST form with CSRF protection.

A relationship has one row keyed by the two sorted effective member IDs.
The row stores the request direction and whether the recipient accepted.
`FriendService.are_friends(first, second)` is an explicit read API for a future
caller. No ACL, diary integration, public friends list, or automatic checks
on settings are installed.
