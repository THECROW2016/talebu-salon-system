ALL = ["clients.read","clients.write","wallet.read","wallet.write","appointments.read","appointments.write",
       "pos.sell","pos.discount","staff.read","staff.write","attendance.write","services.read","services.write",
       "inventory.read","inventory.write","expenses.read","expenses.write","reports.read",
       "users.manage","audit.read","settings.write"]
ROLES = {
  "Admin": ["*"],
  "Manager": [p for p in ALL if p not in ("users.manage","settings.write")],
  "Receptionist": ["clients.read","clients.write","wallet.read","wallet.write","appointments.read",
                   "appointments.write","pos.sell","services.read","staff.read","attendance.write","inventory.read"],
  "Stylist": ["clients.read","appointments.read","services.read"],
}
