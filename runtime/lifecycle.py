"""Windows process lifecycle and single-instance protection."""

import win32api
import win32con
import win32event
import win32job
import win32process
import winerror


class ProcessJob:
    def __init__(self):
        self.handle = win32job.CreateJobObject(None, "")

        try:
            limits = win32job.QueryInformationJobObject(
                self.handle,
                win32job.JobObjectExtendedLimitInformation,
            )

            limits["BasicLimitInformation"]["LimitFlags"] |= (
                win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            )

            win32job.SetInformationJobObject(
                self.handle,
                win32job.JobObjectExtendedLimitInformation,
                limits,
            )

        except BaseException:
            self.close()
            raise

    def attach(self, pid):
        process = win32api.OpenProcess(
            win32con.PROCESS_SET_QUOTA
            | win32con.PROCESS_TERMINATE,
            False,
            pid,
        )

        try:
            win32job.AssignProcessToJobObject(
                self.handle,
                process,
            )
        finally:
            process.Close()

    def close(self):
        if self.handle is not None:
            self.handle.Close()
            self.handle = None


class SingleInstance:
    def __init__(self):
        self.handle = win32event.CreateMutex(
            None,
            False,
            r"Local\HR-Presents-AEGIS-Desktop",
        )

        if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
            self.handle.Close()
            self.handle = None
            raise RuntimeError("AEGIS is already running")

    def close(self):
        if self.handle is not None:
            self.handle.Close()
            self.handle = None
