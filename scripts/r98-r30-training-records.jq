# Pinned R30 public records only. See r98-r30-training-records-origins.json.
# Keep discrepancies visible. Never evaluate the training file as code.
def require_check($ok; $reason): if $ok then . else error($reason) end;
def counts:
  split("\n") | map(select(startswith("| ")) | split("|") |
    select(length==5 and (.[3]|test("[0-9]"))) |
    {total:(.[1]|contains("**Total**")), n:(.[3]|gsub("[^0-9]";"")|tonumber)});
def groups:
  group_by(.name|split("/")[0]) | map({
    source: (.[0].name|split("/")[0]), files:length,
    lines:(map(.lines)|add), weight:(map(.weight)|add)
  });
def get_steps($pattern):
  [capture($pattern).steps|tonumber] |
  require_check(length==1; "missing steps") | .[0];

require_check(length==290; "unexpected file count") |
require_check((map(.name)|unique|length)==length; "duplicate dataset entry") |
require_check(all(.[]; keys==["lines","name","weight"] and .lines>0 and .weight>0);
              "unexpected record") |
groups as $sources |
($card|counts) as $rows |
require_check($rows==($first|counts); "historical table changed") |
require_check(($rows|length)==33 and ($rows|map(select(.total))|length)==1;
              "unexpected table layout") |
($rows|map(select(.total|not).n)|sort) as $items |
($rows|map(select(.total).n)|first) as $stated |
($sources|map(.lines)|add) as $configured |
($sources|map(select(.source=="amazon-qa-train-pairs.jsonl.gz"))) as $amazon |
require_check(($amazon|length)==1 and ($sources|length)==33; "source group absent") |
require_check(($sources|map(select(.source!=$amazon[0].source).lines)|sort)==$items;
              "group counts disagree") |
require_check($stated==$configured and ($items|add)+$amazon[0].lines==$configured;
              "unexplained total") |
require_check(($card|ascii_downcase|contains("amazon")|not); "review card references") |
($card|get_steps("during (?<steps>[0-9]+)k steps") * 1000) as $documented |
($script|get_steps("#python [^\\n]*--steps (?<steps>[0-9]+) ")) as $comment |
require_check($documented==($first|get_steps("during (?<steps>[0-9]+)k steps") * 1000);
              "historical step count changed") |
require_check(($modules[0]|map(.type|split(".")|last))==["Transformer","Pooling","Normalize"]
              and $pool[0].pooling_mode_mean_tokens==true and $pool[0].pooling_mode_cls_token==false
              and $pool[0].word_embedding_dimension==384 and $sentence[0].max_seq_length==256;
              "sentence embedding configuration") |
require_check(($converter|contains("https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2"))
              and ($script|contains("torch.nn.functional.normalize(embeddings, p=2, dim=1)"))
              and ($script|contains("self.mean_pooling(model_output, kwargs['attention_mask'])"));
              "upstream link or pooling mismatch") |
{configured_files:length, groups:($sources|length), listed_rows:($items|length),
 listed_sum:($items|add), stated_total:$stated, configured_total:$configured,
 gap:($configured-($items|add)), additional_group:$amazon[0],
 steps_on_card:$documented, steps_in_comment:$comment,
 different_step_counts:($documented!=$comment),
 max_sentence_length:$sentence[0].max_seq_length,
 mean_pooling:$pool[0].pooling_mode_mean_tokens, width:$pool[0].word_embedding_dimension,
 normalizer:($modules[0][2].type), verified_actual_training_steps:false,
 verified_dataset_rights:false, training_executed:false}
