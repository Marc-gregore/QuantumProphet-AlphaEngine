import React, { memo } from "react";

interface Props {
    progress: number;
    statusText: string;
}

function ProgressBar({ progress, statusText }: Props) {
    return (
        <div className="bg-gray-900 border-b border-gray-800 p-3 shadow-md">
            <div className="max-w-7xl mx-auto flex flex-col gap-2">
                <div className="flex justify-between items-center text-xs text-gray-400 font-semibold uppercase tracking-wider">
                    <span>{statusText}</span>
                    <span>{Math.round(progress)}%</span>
                </div>
                <div className="w-full bg-gray-800 rounded-full h-1.5 overflow-hidden">
                    <div
                        className="bg-emerald-500 h-1.5 rounded-full transition-all duration-300 ease-out shadow-[0_0_10px_rgba(16,185,129,0.8)]"
                        style={{ width: `${Math.max(2, progress)}%` }}
                    />
                </div>
            </div>
        </div>
    );
}

export default memo(ProgressBar);
