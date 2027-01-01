# telegram bot for console control
# /success, /fail - password stuff
# /interface - manage network interfaces (temporary, in memory only)
# /glitch - screen interference effect

import threading
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, ConversationHandler, ContextTypes, filters

# conversation states
WAITING_FOR_ID, WAITING_FOR_ACTION = range(2)


class TelegramBot:
    def __init__(self, token: str, console_widget=None):
        self.token = token
        self.console_widget = console_widget
        self.main_window = None  # for glitch effect
        self.application = None
        self._thread = None

    def set_console(self, console_widget):
        self.console_widget = console_widget

    def set_main_window(self, window):
        self.main_window = window

    def _get_console_system(self):
        #get ConsoleSystem from widget
        if self.console_widget:
            return self.console_widget.console_system
        return None

    async def _success_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        # /success came in
        if self.console_widget:
            from PyQt6.QtCore import QMetaObject, Qt, Q_ARG
            QMetaObject.invokeMethod(
                self.console_widget,
                "process_telegram_command",
                Qt.ConnectionType.QueuedConnection,
                Q_ARG(str, "/success")
            )
            await update.message.reply_text("Sucessfully successed")
        else:
            await update.message.reply_text("not conected")

    async def _fail_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        # /fail came in
        if self.console_widget:
            from PyQt6.QtCore import QMetaObject, Qt, Q_ARG
            QMetaObject.invokeMethod(
                self.console_widget,
                "process_telegram_command",
                Qt.ConnectionType.QueuedConnection,
                Q_ARG(str, "/false")
            )
            await update.message.reply_text("Sucessfully blocked")
        else:
            await update.message.reply_text("not conected")

    async def _glitch_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        # /glitch - screen interference
        if self.main_window:
            from PyQt6.QtCore import QMetaObject, Qt
            QMetaObject.invokeMethod(
                self.main_window,
                "trigger_glitch",
                Qt.ConnectionType.QueuedConnection
            )
            await update.message.reply_text("glitch triggered")
        else:
            await update.message.reply_text("not connected")

    async def _interface_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        console = self._get_console_system()
        if not console:
            await update.message.reply_text("not connected")
            return ConversationHandler.END

        interfaces = console.get_interfaces()

        if not interfaces:
            await update.message.reply_text("no interfaces found")
            return ConversationHandler.END

        # build list
        lines = ["Network Interfaces:\n"]
        for iface in interfaces:
            lines.append(f"{iface.get('id')}: {iface.get('name')} [{iface.get('status')}]")

        lines.append(f"\nEnter ID (1-{len(interfaces)}) or /cancel:")

        await update.message.reply_text("\n".join(lines))
        return WAITING_FOR_ID

    async def _interface_receive_id(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        text = update.message.text.strip()

        try:
            iface_id = int(text)
        except ValueError:
            await update.message.reply_text("enter a number")
            return WAITING_FOR_ID

        console = self._get_console_system()
        if not console:
            await update.message.reply_text("not connected")
            return ConversationHandler.END

        interfaces = console.get_interfaces()

        # find interface by id
        iface = None
        for i in interfaces:
            if i.get("id") == iface_id:
                iface = i
                break

        if not iface:
            await update.message.reply_text(f"interface {iface_id} not found")
            return WAITING_FOR_ID

        #save selected id for next step
        context.user_data["selected_iface_id"] = iface_id

        keyboard = [["/up", "/down"], ["/cancel"]]
        reply_markup = ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)

        await update.message.reply_text("choose action:", reply_markup=reply_markup)
        return WAITING_FOR_ACTION

    async def _interface_action(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        action = update.message.text.strip().lower()
        iface_id = context.user_data.get("selected_iface_id")

        if action not in ["/up", "/down"]:
            await update.message.reply_text("Use /up or /down", reply_markup=ReplyKeyboardRemove())
            return WAITING_FOR_ACTION

        new_status = "UP" if action == "/up" else "DOWN"

        console = self._get_console_system()
        if not console:
            await update.message.reply_text("not connected")
            return ConversationHandler.END

        # get current status
        interfaces = console.get_interfaces()
        iface = None
        for i in interfaces:
            if i.get("id") == iface_id:
                iface = i
                break

        if not iface:
            await update.message.reply_text("interface not found")
            return ConversationHandler.END

        current_status = iface.get("status", "UP")

        if current_status == new_status:
            await update.message.reply_text(
                f"{iface.get('name')} is already {new_status.lower()}",
                reply_markup=ReplyKeyboardRemove()
            )
        else:
            # change in memory only
            console.set_interface_status(iface_id, new_status)
            await update.message.reply_text(
                f"{iface.get('name')} changed to {new_status.lower()}",
                reply_markup=ReplyKeyboardRemove()
            )

        return ConversationHandler.END

    async def _cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("Cancelled", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END

    def start(self):
        #run bot in separate thread so it doesnt block the gui
        def run_bot():
            import asyncio
            asyncio.set_event_loop(asyncio.new_event_loop())
            self.application = Application.builder().token(self.token).build()

            # basic commands
            self.application.add_handler(CommandHandler("success", self._success_handler))
            self.application.add_handler(CommandHandler("fail", self._fail_handler))
            self.application.add_handler(CommandHandler("glitch", self._glitch_handler))

            # interface conversation
            interface_conv = ConversationHandler(
                entry_points=[CommandHandler("interface", self._interface_start)],
                states={
                    WAITING_FOR_ID: [
                        MessageHandler(filters.TEXT & ~filters.COMMAND, self._interface_receive_id),
                        CommandHandler("cancel", self._cancel),
                    ],
                    WAITING_FOR_ACTION: [
                        CommandHandler("up", self._interface_action),
                        CommandHandler("down", self._interface_action),
                        CommandHandler("cancel", self._cancel),
                    ],
                },
                fallbacks=[CommandHandler("cancel", self._cancel)],
            )
            self.application.add_handler(interface_conv)

            self.application.run_polling(drop_pending_updates=True)

        self._thread = threading.Thread(target=run_bot, daemon=True)
        self._thread.start()

    def stop(self):
        if self.application:
            self.application.stop()
