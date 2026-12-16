// Link the same objects as the Mac app with a separate test entry point.
#include <QApplication>
#include <QClipboard>
#include <QFileInfo>
#include <QPixmap>
#include <QPlainTextEdit>
#include <QTemporaryDir>
#include <QDebug>

#include "display.h"
#include "editor.h"
#include "edsac.h"
#include "menu.h"
#include "settings.h"

extern QClipboard *clipboard;

int main(int argc, char **argv) {
    QApplication app(argc, argv);
    QTemporaryDir prefs;
    if (!prefs.isValid()) return 1;
    QSettings::setDefaultFormat(QSettings::IniFormat);
    QSettings::setPath(QSettings::IniFormat, QSettings::UserScope, prefs.path());
    app.setOrganizationName("QEdsac Packaging");
    app.setApplicationName("Hello test");
    clipboard = app.clipboard();
    if (QGuiApplication::platformName() != "cocoa") return 2;
    const QString tape = LIBRARY_DIRECTORY + "/Demonstration Programs/Hello.txt";
    const QString url = "file://" DOC_DIR "/EdsacTG.pdf";
    if (!QFileInfo(tape).isReadable() || !QFileInfo(QUrl(url).toLocalFile()).isReadable()
        || QPixmap(":/splash.png").isNull() || !QFileInfo::exists(":/Bell.wav")
        || !QFileInfo::exists(":/tapes/catalog.ini")) {
        qCritical() << "Missing resources" << tape << url;
        return 3;
    }
    menu = new Menu();
    menu->show();
    Settings::set_sound(false);
    Settings::set_real_time(false);
    Settings::set_initial_orders(2);
    Edit_Window::open_file(tape);
    app.processEvents();
    auto paper = display->findChild<QPlainTextEdit *>();
    if (!menu->isVisible() || !display->isVisible() || !paper ||
        !Edit_Window::current_window()) return 4;
    edsac->clear();
    edsac->start();
    if (!paper->toPlainText().trimmed().isEmpty()) return 5;
    edsac->reset();
    const QString output = paper->toPlainText().trimmed();
    qInfo() << "Hello.txt with Initial Orders 2, Start then Reset. Output" << output;
    return output == "HI" ? 0 : 6;
}
