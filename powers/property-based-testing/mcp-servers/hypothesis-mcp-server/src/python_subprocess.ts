/**
 * Python Subprocess Wrapper
 * 
 * Manages a Python subprocess for executing Hypothesis operations.
 * Handles process lifecycle, communication, and error handling.
 */

import { spawn, ChildProcess } from 'child_process';

/**
 * Result of a Python subprocess execution
 */
export interface PythonExecutionResult {
    success: boolean;
    output: string;
    error: string;
    exitCode: number | null;
}

/**
 * Configuration for Python subprocess execution
 */
export interface PythonExecutionConfig {
    timeout?: number; // Timeout in milliseconds
    cwd?: string; // Working directory
    env?: Record<string, string>; // Environment variables
}

/**
 * Wrapper for Python subprocess execution
 */
export class PythonSubprocess {
    private pythonPath: string;
    private activeProcesses: Set<ChildProcess>;

    constructor(pythonPath: string = 'python3') {
        this.pythonPath = pythonPath;
        this.activeProcesses = new Set();
    }

    /**
     * Execute Python code in a subprocess
     * 
     * @param code Python code to execute
     * @param config Execution configuration
     * @returns Execution result
     */
    async execute(
        code: string,
        config: PythonExecutionConfig = {}
    ): Promise<PythonExecutionResult> {
        const timeout = config.timeout || 60000; // Default 60 second timeout
        const cwd = config.cwd || process.cwd();
        const env = { ...process.env, ...config.env };

        return new Promise((resolve) => {
            let stdout = '';
            let stderr = '';
            let timedOut = false;

            // Spawn Python process with -c flag to execute code directly
            const pythonProcess = spawn(this.pythonPath, ['-c', code], {
                cwd,
                env,
                stdio: ['pipe', 'pipe', 'pipe'],
            });

            this.activeProcesses.add(pythonProcess);

            // Set up timeout
            const timeoutId = setTimeout(() => {
                timedOut = true;
                pythonProcess.kill('SIGTERM');

                // Force kill after 5 seconds if still running
                setTimeout(() => {
                    if (!pythonProcess.killed) {
                        pythonProcess.kill('SIGKILL');
                    }
                }, 5000);
            }, timeout);

            // Collect stdout
            pythonProcess.stdout?.on('data', (data) => {
                stdout += data.toString();
            });

            // Collect stderr
            pythonProcess.stderr?.on('data', (data) => {
                stderr += data.toString();
            });

            // Handle process exit
            pythonProcess.on('close', (exitCode) => {
                clearTimeout(timeoutId);
                this.activeProcesses.delete(pythonProcess);

                if (timedOut) {
                    resolve({
                        success: false,
                        output: stdout,
                        error: `Execution timed out after ${timeout}ms`,
                        exitCode: null,
                    });
                } else {
                    resolve({
                        success: exitCode === 0,
                        output: stdout,
                        error: stderr,
                        exitCode,
                    });
                }
            });

            // Handle process errors
            pythonProcess.on('error', (error) => {
                clearTimeout(timeoutId);
                this.activeProcesses.delete(pythonProcess);

                resolve({
                    success: false,
                    output: stdout,
                    error: `Failed to spawn Python process: ${error.message}`,
                    exitCode: null,
                });
            });
        });
    }

    /**
     * Execute a Python script file
     * 
     * @param scriptPath Path to Python script
     * @param args Command line arguments
     * @param config Execution configuration
     * @returns Execution result
     */
    async executeScript(
        scriptPath: string,
        args: string[] = [],
        config: PythonExecutionConfig = {}
    ): Promise<PythonExecutionResult> {
        const timeout = config.timeout || 60000;
        const cwd = config.cwd || process.cwd();
        const env = { ...process.env, ...config.env };

        return new Promise((resolve) => {
            let stdout = '';
            let stderr = '';
            let timedOut = false;

            // Spawn Python process to execute script
            const pythonProcess = spawn(this.pythonPath, [scriptPath, ...args], {
                cwd,
                env,
                stdio: ['pipe', 'pipe', 'pipe'],
            });

            this.activeProcesses.add(pythonProcess);

            // Set up timeout
            const timeoutId = setTimeout(() => {
                timedOut = true;
                pythonProcess.kill('SIGTERM');

                setTimeout(() => {
                    if (!pythonProcess.killed) {
                        pythonProcess.kill('SIGKILL');
                    }
                }, 5000);
            }, timeout);

            // Collect stdout
            pythonProcess.stdout?.on('data', (data) => {
                stdout += data.toString();
            });

            // Collect stderr
            pythonProcess.stderr?.on('data', (data) => {
                stderr += data.toString();
            });

            // Handle process exit
            pythonProcess.on('close', (exitCode) => {
                clearTimeout(timeoutId);
                this.activeProcesses.delete(pythonProcess);

                if (timedOut) {
                    resolve({
                        success: false,
                        output: stdout,
                        error: `Script execution timed out after ${timeout}ms`,
                        exitCode: null,
                    });
                } else {
                    resolve({
                        success: exitCode === 0,
                        output: stdout,
                        error: stderr,
                        exitCode,
                    });
                }
            });

            // Handle process errors
            pythonProcess.on('error', (error) => {
                clearTimeout(timeoutId);
                this.activeProcesses.delete(pythonProcess);

                resolve({
                    success: false,
                    output: stdout,
                    error: `Failed to execute script: ${error.message}`,
                    exitCode: null,
                });
            });
        });
    }

    /**
     * Check if Python is available
     * 
     * @returns True if Python is available
     */
    async checkAvailability(): Promise<boolean> {
        try {
            const result = await this.execute('print("ok")', { timeout: 5000 });
            return result.success && result.output.trim() === 'ok';
        } catch {
            return false;
        }
    }

    /**
     * Get Python version
     * 
     * @returns Python version string or null if unavailable
     */
    async getVersion(): Promise<string | null> {
        try {
            const result = await this.execute(
                'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")',
                { timeout: 5000 }
            );
            return result.success ? result.output.trim() : null;
        } catch {
            return null;
        }
    }

    /**
     * Check if a Python package is installed
     * 
     * @param packageName Name of the package
     * @returns True if package is installed
     */
    async checkPackage(packageName: string): Promise<boolean> {
        try {
            const result = await this.execute(
                `import ${packageName}; print("installed")`,
                { timeout: 5000 }
            );
            return result.success && result.output.trim() === 'installed';
        } catch {
            return false;
        }
    }

    /**
     * Get package version
     * 
     * @param packageName Name of the package
     * @returns Package version or null if not installed
     */
    async getPackageVersion(packageName: string): Promise<string | null> {
        try {
            const result = await this.execute(
                `import ${packageName}; print(getattr(${packageName}, '__version__', 'unknown'))`,
                { timeout: 5000 }
            );
            return result.success ? result.output.trim() : null;
        } catch {
            return null;
        }
    }

    /**
     * Clean up all active processes
     */
    async cleanup(): Promise<void> {
        const killPromises = Array.from(this.activeProcesses).map((process) => {
            return new Promise<void>((resolve) => {
                if (process.killed) {
                    resolve();
                    return;
                }

                process.once('close', () => resolve());
                process.kill('SIGTERM');

                // Force kill after 5 seconds
                setTimeout(() => {
                    if (!process.killed) {
                        process.kill('SIGKILL');
                    }
                    resolve();
                }, 5000);
            });
        });

        await Promise.all(killPromises);
        this.activeProcesses.clear();
    }

    /**
     * Get the Python path being used
     */
    getPythonPath(): string {
        return this.pythonPath;
    }

    /**
     * Get count of active processes
     */
    getActiveProcessCount(): number {
        return this.activeProcesses.size;
    }
}
