#include <cstring>
#include "../../src/replay/viewer_io.h"
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <string>
#include <thread>

static unsigned checks;
#define CHECK(x) do { ++checks; if (!(x)) { std::fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)

template<class F> static bool eventually(F predicate)
{
    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(60);
    while (!predicate()) {
        if (std::chrono::steady_clock::now() >= deadline) return false;
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    return true;
}

static void command_file(const std::string& text)
{
    FILE* fp = replay_paths::open("command.tmp", "wb");
    CHECK(fp);
    CHECK(fwrite(text.data(), 1, text.size(), fp) == text.size());
    CHECK(fclose(fp) == 0);
    CHECK(replay_paths::replace("command.tmp", "command.txt"));
}

static std::string read_status()
{
    std::ifstream file("status.json", std::ios::binary);
    if (!file) return "\1"; // Windows can transiently deny an open during replace.
    return {std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>()};
}

static void mailbox()
{
    rv::ViewerIO io("command.txt", "status.json");
    std::string out = "unchanged";
    CHECK(!io.command(&out) && out == "unchanged");
    command_file("pause\n");
    CHECK(eventually([&] { return io.command(&out); }));
    CHECK(out == "pause\n");
    CHECK(!io.command(&out));
    for (const std::string& malformed : {std::string{}, std::string(160, 'x'),
                                       std::string("seek 1\0resume", 13)}) {
        command_file(malformed);
        CHECK(eventually([&] { return io.command(&out); }));
        CHECK(out == "invalid");
        CHECK(!io.command(&out));
    }
    /* An occupied command mailbox does not overwrite or consume the next file. */
    command_file("step");
    CHECK(eventually([&] {
        FILE* fp = replay_paths::open("command.txt", "rb");
        if (!fp) return true;
        fclose(fp); return false;
    }));
    command_file("resume");
    CHECK(eventually([&] { return io.command(&out); }));
    CHECK(out == "step");
    CHECK(eventually([&] { return io.command(&out); }));
    CHECK(out == "resume");

    const std::string a = "{\"value\":\"" + std::string(16384, 'a') + "\"}\n";
    const std::string b = "{\"value\":\"" + std::string(32768, 'b') + "\"}\n";
    CHECK(eventually([&] { io.status(a); return read_status() == a; }));
    for (unsigned i = 0; i < 20; ++i) {
        const auto& next = i % 2 ? a : b;
        CHECK(eventually([&] {
            io.status(next);
            const auto read = read_status();
            if (read == "\1") return false;
            CHECK(read == a || read == b); // never empty/truncated/partly replaced
            return read == next;
        }));
    }
}

int main()
{
    mailbox(); // destructor joins an active polling/writing worker
    {
        rv::ViewerIO missing("absent/command.txt", "absent/status.json");
        missing.status("{}");
    } // missing paths must not strand shutdown
    std::printf("PASS %u checks\n", checks);
}
