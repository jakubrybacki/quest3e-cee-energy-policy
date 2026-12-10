function merge_mh_chains(src, dst, modname)
% Merge single-chain Metropolis-Hastings runs into one sampler with numel(src) chains.
%
% src     : cell array of the metropolis folders of the single-chain runs (one chain each)
% dst     : metropolis folder of the merged run (must exist and be empty)
% modname : name of the mod-file
%
% The draws of chain k are copied to <modname>_mh<f>_blck<k>.mat, and the MH history records
% of the runs are combined chain by chain, so that Dynare (load_mh_file) reads the folder as
% one run with numel(src) chains. All runs must have the same number of draws and files.

nchains = numel(src);
pattern = [modname '_mh_history_*.mat'];
nh = numel(dir(fullfile(src{1}, pattern)));
if nh == 0
    error('merge_mh_chains: no MH history file in %s', src{1});
end
for k = 1:nchains
    if numel(dir(fullfile(src{k}, pattern))) ~= nh
        error('merge_mh_chains: run %d has a different number of MH history files', k);
    end
    files = dir(fullfile(src{k}, [modname '_mh*_blck1.mat']));
    for i = 1:numel(files)
        tok = regexp(files(i).name, ['^' modname '_mh(\d+)_blck1\.mat$'], 'tokens', 'once');
        if ~isempty(tok)
            copyfile(fullfile(src{k}, files(i).name), ...
                     fullfile(dst, sprintf('%s_mh%s_blck%d.mat', modname, tok{1}, k)));
        end
    end
end

% fields with one entry per chain: by columns (1 x chains) and by rows (chains x ...)
by_column = {'AcceptanceRatio', 'FunctionEvalPerIteration', 'InitialSeeds', 'LastSeeds'};
by_row = {'InitialParameters', 'InitialLogPost', 'LastParameters', 'LastLogPost'};
for h = 0:nh-1
    name = sprintf('%s_mh_history_%d.mat', modname, h);
    s = load(fullfile(src{1}, name), 'record');
    record = s.record;
    if record.Nblck ~= 1
        error('merge_mh_chains: run 1 has %d chains, one is expected', record.Nblck);
    end
    for k = 2:nchains
        s = load(fullfile(src{k}, name), 'record');
        r = s.record;
        if r.Nblck ~= 1 || ~isequal(r.MhDraws, record.MhDraws)
            error('merge_mh_chains: run %d differs in the number of chains or draws', k);
        end
        for f = by_column
            record.(f{1}) = [record.(f{1}), r.(f{1})];
        end
        for f = by_row
            record.(f{1}) = [record.(f{1}); r.(f{1})];
        end
        record.MCMCConcludedSuccessfully = record.MCMCConcludedSuccessfully && r.MCMCConcludedSuccessfully;
    end
    record.Nblck = nchains;
    save(fullfile(dst, name), 'record');
end
end
