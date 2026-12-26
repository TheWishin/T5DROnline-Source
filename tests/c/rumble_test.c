/* Compile the actual worker behind its explicit fake sink. No physical I/O. */
#include <windows.h>
#include <xinput.h>
#include <assert.h>
static volatile LONG emergency_calls, emergency_mask;
static DWORD WINAPI fake_xinput(DWORD slot, XINPUT_VIBRATION* value)
{
    assert(value->wLeftMotorSpeed == 0 && value->wRightMotorSpeed == 0);
    InterlockedOr(&emergency_mask, 1L << slot);
    InterlockedIncrement(&emergency_calls);
    return ERROR_SUCCESS;
}
#define XInputSetState fake_xinput
static volatile LONG test_input_allowed = 1;
int padh_rumble_input_allowed(void) { return test_input_allowed; }
#include <pad_rumble_win32.c>
#include <assert.h>
static void wait_calls(LONG n)
{
    ULONGLONG until = GetTickCount64() + 4000;
    while (InterlockedCompareExchange(&completed_calls, 0, 0) < n && GetTickCount64() < until) Sleep(2);
    assert(InterlockedCompareExchange(&completed_calls, 0, 0) >= n);
}
int main(int argc, char** argv)
{
    assert(argc >= 2);
    const char* mode = argc > 2 ? argv[2] : argv[1];
    if (!strcmp(mode, "off-no-diagnostics")) {
        padh_rumble_backend_init();
        assert(!level && !worker && !wake_event && !worker_done);
        padh_rumble_timed(0, 1, 255, 1000);
        padh_rumble_emergency_stop(); padh_rumble_shutdown();
        assert(!calls && !emergency_calls);
        printf("Off: no worker, event, or output call\n"); return 0;
    }
    if (!strcmp(mode, "preinit-off")) padh_rumble_enable(0);
    padh_rumble_backend_init();
    assert(test_mode && test_log && worker);
    assert(padh_has_actuator(0) && padh_has_actuator(1));
    assert(!padh_has_actuator(2) && !padh_has_actuator(7));

    if (!strcmp(mode, "off") || !strcmp(mode, "preinit-off")) { padh_rumble_timed(0, 1, 255, 500); padh_rumble_shutdown(); return 0; }
    if (!strcmp(mode, "noactuator")) {
        padh_rumble_timed(2, 1, 255, 50); padh_rumble_shutdown(); return 0;
    }
    if (!strcmp(mode, "native")) {
        padh_rumble(0, 2, 128); wait_calls(1);
        padh_rumble(0, 2, 128);
        padh_rumble(0, 0, 0); wait_calls(2); padh_rumble_shutdown(); return 0;
    }
    if (!strcmp(mode, "timeout")) {
        padh_rumble_timed(0, 1, 128, 999999); wait_calls(1); wait_calls(2);
        padh_rumble_shutdown(); return 0;
    }
    if (!strcmp(mode, "multi")) {
        padh_rumble_timed(0, 1, 128, 1000);
        padh_rumble_timed(1, 0, 64, 1000); wait_calls(2);
        padh_rumble_stop_all(); wait_calls(4); padh_rumble_shutdown(); return 0;
    }
    if (!strcmp(mode, "small")) padh_rumble_timed(0, 255, 0, 1000);
    else if (!strcmp(mode, "big")) padh_rumble_timed(0, 0, 1, 1000);
    else padh_rumble_timed(0, 255, 128, 1000);
    if (!strcmp(mode, "stuck-driver")) {
        ULONGLONG until = GetTickCount64() + 4000;
        while (!test_inflight && GetTickCount64() < until) Sleep(1);
        assert(test_inflight);
        HANDLE old_worker = worker, old_wake = wake_event, old_done = worker_done;
        FILE* old_log = test_log;
        ULONGLONG start = GetTickCount64(); padh_rumble_shutdown();
        ULONGLONG elapsed = GetTickCount64() - start;
        assert(elapsed >= 900 && elapsed < 1500);
        assert(worker == old_worker && wake_event == old_wake && worker_done == old_done && test_log == old_log);
        assert(WaitForSingleObject(worker_done, 7000) == WAIT_OBJECT_0);
        printf("bounded_shutdown_ms=%llu resources_retained=1\n", (unsigned long long)elapsed);
        return 0;
    }
    if (!strcmp(mode, "shutdown-race")) {
        ULONGLONG until = GetTickCount64() + 4000;
        while (!InterlockedCompareExchange(&test_inflight, 0, 0) && GetTickCount64() < until) Sleep(1);
        assert(test_inflight);
        padh_rumble_shutdown(); return 0;
    }
    wait_calls(1);
    if (!strcmp(mode, "emergency")) {
        AcquireSRWLockExclusive(&request_lock);
        ULONGLONG start = GetTickCount64(); padh_rumble_emergency_stop();
        assert(GetTickCount64() - start < 250);
        ULONGLONG until = GetTickCount64() + 4000;
        while (!emergency_calls && GetTickCount64() < until) Sleep(1);
        assert(emergency_calls == 1 && emergency_mask == 1);
        ReleaseSRWLockExclusive(&request_lock);
        printf("fatal_zero_attempts=1 lock_wait=0\n");
        padh_rumble_shutdown(); return 0;
    }
    if (!strcmp(mode, "shutdown")) return 0;
    if (!strcmp(mode, "dedup") || !strcmp(mode, "slow")) {
        LARGE_INTEGER b, e, f; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&b);
        for (int i = 0; i < 10000; ++i) padh_rumble_timed(0, 1, 128, 1000);
        QueryPerformanceCounter(&e);
        double us = (double)(e.QuadPart - b.QuadPart) * 1e6 / f.QuadPart;
        printf("setter_10000_us=%.2f\n", us);
        assert(us < 200000);
    }
    if (!strcmp(mode, "inputpause")) {
        InterlockedExchange(&test_input_allowed, 0); wait_calls(2);
        InterlockedExchange(&test_input_allowed, 1);
    } else if (!strcmp(mode, "dialog")) {
        padh_rumble_port_pause(0, 1); wait_calls(2);
        padh_rumble_timed(0, 1, 255, 500);
        padh_rumble_port_pause(0, 0);
    } else if (!strcmp(mode, "pause")) {
        padh_rumble_pause(1); wait_calls(2);
        padh_rumble_timed(0, 1, 255, 500);
        padh_rumble_pause(0);
    } else if (!strcmp(mode, "remove")) {
        AcquireSRWLockExclusive(&request_lock);
        InterlockedExchange(&routes[0], 0);
        ReleaseSRWLockExclusive(&request_lock);
        SetEvent(wake_event); wait_calls(2);
        assert(!padh_has_actuator(0));
    } else if (!strcmp(mode, "disable")) {
        padh_rumble_enable(0); wait_calls(2);
        padh_rumble_timed(0, 1, 255, 500);
        padh_rumble_enable(1);
    } else if (!strcmp(mode, "expiry")) { wait_calls(2); }
    else { padh_rumble_stop_all(); wait_calls(2); }
    padh_rumble_shutdown();
    return 0;
}
