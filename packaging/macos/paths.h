#pragma once
// Supply the upstream build's DATA_DIR and DOC_DIR settings. Its global
// constants are initialised before QApplication, so use dyld for the path.
#include <mach-o/dyld.h>
#include <QDir>
#include <QFileInfo>
#include <QUrl>
#include <vector>

inline QString bundleResources() {
    static const QString path = [] {
        uint32_t size = 0;
        _NSGetExecutablePath(nullptr, &size);
        std::vector<char> buf(size);
        if (!size || _NSGetExecutablePath(buf.data(), &size) != 0)
            qFatal("Cannot locate the QEdsac executable");
        QDir dir = QFileInfo(QString::fromUtf8(buf.data())).absoluteDir();
        return QDir::cleanPath(dir.absoluteFilePath("../Resources"));
    }();
    return path;
}

// settings.h appends "/Edsac Tapes". menu.cc prepends "file://" and appends
// a PDF filename. Encode the directory for URLs, including spaces, # and %.
#define DATA_DIR bundleResources() +
#define DOC_DIR + QUrl::fromLocalFile(bundleResources() + "/doc").path(QUrl::FullyEncoded) +
