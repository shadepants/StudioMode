/**
 * Type definitions for Hypothesis MCP Server
 */

/**
 * Server health status
 */
export interface HealthStatus {
    status: 'healthy' | 'unhealthy';
    server: string;
    version: string;
    python_subprocess: 'running' | 'error';
    timestamp: string;
    error?: string;
}

/**
 * Version information
 */
export interface VersionInfo {
    server_version: string;
    python_version: string;
    hypothesis_version: string;
    node_version: string;
    error?: string;
}

/**
 * Dependency check result for a single dependency
 */
export interface DependencyResult {
    installed: boolean;
    version?: string;
    error?: string;
}

/**
 * Dependency check results
 */
export interface DependencyCheckResult {
    all_dependencies_installed: boolean;
    dependencies: Record<string, DependencyResult>;
    missing: string[];
    error?: string;
}

/**
 * Tool execution result
 */
export interface ToolResult {
    content: Array<{
        type: string;
        text: string;
    }>;
    isError?: boolean;
}
