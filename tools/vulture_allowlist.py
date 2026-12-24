"""Names vulture thinks unused, each checked by hand: what calls them, it can't see.

arcadekit calls a game's ``pointed``; arcadeshell reads its ``score``, and its screens
call the keeper's host methods; Flet reads the page's settings. Rewrite with
``python -m vulture src --min-confidence 60 --make-whitelist``, only after checking.
"""

_.pointed  # unused method (src\magicallocks\lock.py)
_.score  # unused attribute (src\magicallocks\lock.py): arcadeshell keeps it
_.phase  # unused attribute (src\magicallocks\lock.py): arcadekit's, read by its over
_.player  # unused method (src\magicallocks\keeper.py)
_.remember_variant  # unused method (src\magicallocks\keeper.py)
_.records  # unused method (src\magicallocks\keeper.py)
_.finished  # unused method (src\magicallocks\keeper.py)
_.prize_earned  # unused method (src\magicallocks\keeper.py)
_.title  # unused attribute (src\magicallocks\phone\app.py)
_.bgcolor  # unused attribute (src\magicallocks\phone\app.py)
_.on_app_lifecycle_state_change  # unused attribute (src\magicallocks\phone\app.py)
_.value  # unused attribute (src\magicallocks\phone\app.py): Flet shows a Text's value
_.visible  # unused attribute (src\magicallocks\phone\app.py): Flet shows a control only while visible
_.behind  # unused method (src\magicallocks\drawing\menus.py): menukit's Flow calls it
_.content  # unused attribute (src\magicallocks\phone\glassbar.py): Flet shows a button's and a dialog's content
_.mousePressEvent  # unused method (src\magicallocks\desktop\jewelbox.py): Qt calls it
_.paintEvent  # unused method (src\magicallocks\desktop\jewelbox.py): Qt calls it
_.disabled  # unused attribute (src\magicallocks\phone\jewelbox.py): Flet greys the button
_.eventFilter  # unused method (src\magicallocks\desktop\tips.py): Qt calls it
_.takes  # unused method (src\magicallocks\lessoncard.py, src\magicallocks\drawing\jewels.py): hudkit's Page calls it
