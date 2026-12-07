/* The executable of a macOS game bundle: runs the bundle's gamelaunch.
 *
 * tools/mac-build compiles this and puts it in the bundle as
 * Contents/MacOS/gamelaunch-stub. The bundle's Info.plist says what to run:
 *
 *   GamelaunchID        the game's id: Contents/Resources/gamelaunch/<id>.conf
 *   GamelaunchVariant   optional: start this variant (a VARIANTS flag)
 *   GamelaunchBundle    optional: another app in the same folder that holds
 *                       the game (Team Arena's app starts Quake III Arena's)
 *
 * It execs, so the game ends up as the process that the Dock started. Without
 * a terminal, output goes to ~/Library/Logs/gamelaunch/<id>.log, and
 * gamelaunch shows its errors as alerts.
 */
#include <CoreFoundation/CoreFoundation.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static void fail(const char *what, const char *detail) {
    fprintf(stderr, "gamelaunch-stub: %s: %s\n", what, detail);
    if (!isatty(2)) {
        CFStringRef title = CFStringCreateWithCString(NULL, what, kCFStringEncodingUTF8);
        CFStringRef text = CFStringCreateWithCString(NULL, detail, kCFStringEncodingUTF8);
        CFUserNotificationDisplayAlert(0, kCFUserNotificationStopAlertLevel, NULL, NULL, NULL, title, text,
                                       NULL, NULL, NULL, NULL);
    }
    exit(1);
}

/* A string from the main bundle's Info.plist into buf; 0 if it isn't there. */
static int plist_string(CFStringRef key, char *buf, size_t size) {
    CFTypeRef v = CFBundleGetValueForInfoDictionaryKey(CFBundleGetMainBundle(), key);
    return v && CFGetTypeID(v) == CFStringGetTypeID() && CFStringGetCString(v, buf, size, kCFStringEncodingUTF8);
}

/* stdout and stderr to ~/Library/Logs/gamelaunch/<id>.log */
static void log_to_file(const char *id) {
    const char *home = getenv("HOME");
    char path[PATH_MAX];
    int fd;
    if (!home) return;
    snprintf(path, sizeof path, "%s/Library/Logs", home);
    mkdir(path, 0755);
    snprintf(path, sizeof path, "%s/Library/Logs/gamelaunch", home);
    mkdir(path, 0755);
    snprintf(path, sizeof path, "%s/Library/Logs/gamelaunch/%s.log", home, id);
    if ((fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644)) < 0) return;
    dup2(fd, 1);
    dup2(fd, 2);
    if (fd > 2) close(fd);
}

int main(int argc, char **argv) {
    char bundle[PATH_MAX], id[128], variant[64], other[256], script[PATH_MAX + 64];
    CFURLRef url = CFBundleCopyBundleURL(CFBundleGetMainBundle());
    char **args;
    int n = 0, i;

    if (!url || !CFURLGetFileSystemRepresentation(url, true, (UInt8 *)bundle, sizeof bundle))
        fail("This app can't start", "it isn't in an app bundle");
    if (!plist_string(CFSTR("GamelaunchID"), id, sizeof id)) fail("This app can't start", "its Info.plist has no GamelaunchID");
    if (plist_string(CFSTR("GamelaunchBundle"), other, sizeof other)) {
        char *slash = strrchr(bundle, '/');
        size_t left = sizeof bundle - (size_t)(slash + 1 - bundle);
        char need[600];
        if (strchr(other, '/')) fail("This app can't start", "GamelaunchBundle must be an app's name");
        snprintf(slash + 1, left, "%s", other);
        snprintf(need, sizeof need, "It needs %s in the same folder.", other);
        if (access(bundle, F_OK)) fail("This app can't start", need);
    }
    if (!isatty(2)) {
        log_to_file(id);
        setenv("GAMELAUNCH_ALERTS", "1", 1);
    }
    snprintf(script, sizeof script, "%s/Contents/Resources/gamelaunch/gamelaunch", bundle);
    setenv("GAMELAUNCH_BUNDLE", bundle, 1);

    /* bash script [--option] id [-variant] args... */
    if (!(args = calloc((size_t)argc + 6, sizeof *args))) fail("This app can't start", strerror(errno));
    args[n++] = "/bin/bash";
    args[n++] = script;
    i = 1;
    /* From a terminal, --info, --run and --reset-overlay work as on Linux. */
    if (argc > 1 && (!strcmp(argv[1], "--info") || !strcmp(argv[1], "--run") || !strcmp(argv[1], "--reset-overlay"))) {
        args[n++] = argv[1];
        i = 2;
        args[n++] = id;
    } else {
        args[n++] = id;
        if (plist_string(CFSTR("GamelaunchVariant"), variant + 1, sizeof variant - 1)) {
            variant[0] = '-';
            args[n++] = variant;
        }
    }
    for (; i < argc; i++)
        if (strncmp(argv[i], "-psn_", 5)) args[n++] = argv[i];
    execv(args[0], args);
    fail("This app can't start", strerror(errno));
}
