import React, { memo, useRef, useEffect, useState } from "react";
import { Search } from "lucide-react";

interface SearchSuggestion {
    id: string;
    home_team: string;
    away_team: string;
    league: string;
}

interface Props {
    value: string;
    onChange: (val: string) => void;
    matches: SearchSuggestion[];
    onSelectResult: (id: string) => void;
}

function AutocompleteSearch({ value, onChange, matches, onSelectResult }: Props) {
    const [isOpen, setIsOpen] = useState(false);
    const wrapperRef = useRef<HTMLDivElement>(null);

    // Filter matches based on search term
    const suggestions = value.trim() === "" ? [] : matches.filter((m) => {
        const query = value.toLowerCase();
        return (
            m.home_team.toLowerCase().includes(query) ||
            m.away_team.toLowerCase().includes(query) ||
            m.league.toLowerCase().includes(query)
        );
    }).slice(0, 5); // Max 5 suggestions to keep it clean like Google

    useEffect(() => {
        function handleClickOutside(event: MouseEvent) {
            if (wrapperRef.current && !wrapperRef.current.contains(event.target as Node)) {
                setIsOpen(false);
            }
        }
        document.addEventListener("mousedown", handleClickOutside);
        return () => document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    return (
        <div ref={wrapperRef} className="relative w-64 md:w-80 z-50">
            <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400 group-focus-within:text-indigo-400 transition-colors" />
                <input
                    type="text"
                    placeholder="Rechercher équipe ou ligue..."
                    value={value}
                    onChange={(e) => {
                        onChange(e.target.value);
                        setIsOpen(true);
                    }}
                    onFocus={() => setIsOpen(true)}
                    className={`w-full bg-gray-800 border-gray-700 text-sm pl-10 pr-4 py-2 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all ${isOpen && suggestions.length > 0 ? "rounded-t-xl border-b-0" : "rounded-full border"
                        }`}
                />
            </div>

            {/* Dropdown Suggestions */}
            {isOpen && suggestions.length > 0 && (
                <div className="absolute top-full left-0 w-full bg-gray-800 border border-gray-700 border-t-0 rounded-b-xl shadow-2xl overflow-hidden mt-0">
                    <ul>
                        {suggestions.map((s) => (
                            <li
                                key={s.id}
                                onMouseDown={(e) => {
                                    // Use onMouseDown instead of onClick to fire before onBlur/handleClickOutside
                                    e.preventDefault();
                                    onChange(s.home_team); // Update search with team name
                                    onSelectResult(s.id);  // Trigger selection
                                    setIsOpen(false);
                                }}
                                className="px-4 py-2.5 hover:bg-gray-700/50 cursor-pointer flex flex-col gap-0.5 border-t border-gray-800 first:border-t-0 transition-colors"
                            >
                                <div className="flex items-center gap-2 text-sm font-semibold text-gray-200">
                                    <Search className="h-3 w-3 text-gray-500" />
                                    {s.home_team} <span className="text-gray-500 font-normal text-xs">vs</span> {s.away_team}
                                </div>
                                <span className="text-[10px] text-gray-500 ml-5 bg-gray-900 px-1.5 py-0.5 rounded-sm inline-block w-max">
                                    {s.league}
                                </span>
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );
}

export default memo(AutocompleteSearch);
