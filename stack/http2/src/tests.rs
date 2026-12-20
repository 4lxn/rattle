//! RFC 7541 HPACK primitives test suite: integer coding, Huffman coding, and
//! static/dynamic tables.

use crate::hpack::huffman::{self, CODES};
use crate::hpack::integer;
use crate::hpack::table::{DynamicTable, Lookup, ENTRY_OVERHEAD, STATIC_LEN, STATIC_TABLE};
use crate::hpack::Error;

fn unhex(hex: &str) -> Vec<u8> {
    let clean: Vec<u8> = hex.bytes().filter(|b| !b.is_ascii_whitespace()).collect();
    assert_eq!(clean.len() % 2, 0);
    clean
        .chunks_exact(2)
        .map(|pair| u8::from_str_radix(std::str::from_utf8(pair).unwrap(), 16).unwrap())
        .collect()
}

#[test]
fn integer_rfc7541_appendix_c1_examples_and_round_trips() {
    let mut buf = Vec::new();
    integer::encode(5, 0x00, 10, &mut buf).unwrap();
    assert_eq!(buf, [0x0a]);
    assert_eq!(integer::decode(5, &buf), Ok((10, 1)));

    buf.clear();
    integer::encode(5, 0xe0, 1337, &mut buf).unwrap();
    assert_eq!(buf, [0xff, 0x9a, 0x0a]);
    assert_eq!(integer::decode(5, &buf), Ok((1337, 3)));

    buf.clear();
    integer::encode(8, 0x00, 42, &mut buf).unwrap();
    assert_eq!(buf, [0x2a]);
    assert_eq!(integer::decode(8, &buf), Ok((42, 1)));

    // High prefix bits must be preserved by encode and ignored by decode.
    buf.clear();
    integer::encode(4, 0x10, 0, &mut buf).unwrap();
    assert_eq!(buf, [0x10]);
    assert_eq!(integer::decode(4, &buf), Ok((0, 1)));

    for prefix in 1u8..=8 {
        let max_inline = (1u64 << prefix) - 1;
        for &val in &[0, 1, max_inline.saturating_sub(1), max_inline, max_inline + 1, 127, 128, 16384, u64::MAX] {
            let mut enc = Vec::new();
            let high_mask = if prefix < 8 { 0xffu8 << prefix } else { 0 };
            integer::encode(prefix, high_mask, val, &mut enc).unwrap();
            assert_eq!(integer::decode(prefix, &enc), Ok((val, enc.len())), "prefix={prefix} val={val}");
        }
    }
}

#[test]
fn integer_invalid_prefix_truncated_and_overflow_are_refused() {
    let mut buf = Vec::new();
    assert_eq!(integer::encode(0, 0, 1, &mut buf), Err(Error::InvalidPrefix));
    assert_eq!(integer::encode(9, 0, 1, &mut buf), Err(Error::InvalidPrefix));
    assert_eq!(integer::decode(0, &[0]), Err(Error::InvalidPrefix));
    assert_eq!(integer::decode(9, &[0]), Err(Error::InvalidPrefix));

    assert_eq!(integer::decode(5, &[]), Err(Error::Truncated));
    assert_eq!(integer::decode(5, &[0x1f]), Err(Error::Truncated));
    assert_eq!(integer::decode(5, &[0x1f, 0x80]), Err(Error::Truncated));

    // Overlong / u64-overflowing continuation sequences must fail cleanly.
    let overflow = [0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0x02];
    assert_eq!(integer::decode(8, &overflow), Err(Error::IntegerOverflow));
    let overlong_zeros = [0x1f, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0x00];
    assert_eq!(integer::decode(5, &overlong_zeros), Err(Error::IntegerOverflow));
}

#[test]
fn huffman_kraft_sum_and_all_256_byte_values_round_trip() {
    let kraft: u64 = CODES.iter().map(|&(_, len)| 1u64 << (30 - len)).sum();
    assert_eq!(kraft, 1u64 << 30);

    // Every individual byte 0x00..=0xFF must round-trip cleanly.
    for b in 0u8..=255 {
        let mut enc = Vec::new();
        huffman::encode(&[b], &mut enc);
        assert_eq!(enc.len(), huffman::encoded_len(&[b]));
        assert_eq!(huffman::decode(&enc), Ok(vec![b]), "byte {b}");
    }

    let all_bytes: Vec<u8> = (0u8..=255).collect();
    let mut enc = Vec::new();
    huffman::encode(&all_bytes, &mut enc);
    assert_eq!(enc.len(), huffman::encoded_len(&all_bytes));
    assert_eq!(huffman::decode(&enc), Ok(all_bytes));

    assert_eq!(huffman::decode(&[]), Ok(Vec::new()));
    assert_eq!(huffman::encoded_len(&[]), 0);

    // RFC 7541 Appendix C.4.1 "www.example.com"
    let mut host = Vec::new();
    huffman::encode(b"www.example.com", &mut host);
    assert_eq!(host, unhex("f1e3 c2e5 f23a 6ba0 ab90 f4ff"));
    assert_eq!(huffman::decode(&host), Ok(b"www.example.com".to_vec()));
}

#[test]
fn huffman_invalid_padding_and_eos_symbol_are_refused() {
    // 'a' is 5 bits (00011); valid 3-bit padding is 111 -> 0x1f.
    assert_eq!(huffman::decode(&[0x1f]), Ok(b"a".to_vec()));
    // Any 0 bit inside the 3-bit padding must be refused.
    for bad_pad in 0u8..7 {
        let byte = (0x03 << 3) | bad_pad;
        assert_eq!(huffman::decode(&[byte]), Err(Error::InvalidHuffmanPadding), "byte={byte:#04x}");
    }

    // 8 bits of 1s is > 7 bits of padding without forming a symbol -> refused.
    assert_eq!(huffman::decode(&[0xff]), Err(Error::InvalidHuffmanPadding));
    // '0' (5 bits: 00000) + 11 bits of 1s (3 bits in byte 0, 8 bits in byte 1).
    assert_eq!(huffman::decode(&[0x07, 0xff]), Err(Error::InvalidHuffmanPadding));

    // Explicit 30-bit EOS symbol (0x3fffffff) followed by 2 padding 1s -> 0xff, 0xff, 0xff, 0xff.
    assert_eq!(huffman::decode(&[0xff, 0xff, 0xff, 0xff]), Err(Error::HuffmanEos));
    // 'a' (5 bits: 00011) + 30-bit EOS (111 | ffffffff | 111) + 5 pad 1s.
    assert_eq!(huffman::decode(&[0x1f, 0xff, 0xff, 0xff, 0xff]), Err(Error::HuffmanEos));
}

#[test]
fn static_and_dynamic_tables_index_lookup_and_evict_per_rfc7541() {
    assert_eq!(STATIC_LEN, 61);
    let mut table = DynamicTable::new(128);
    assert_eq!(table.get(0), None);
    assert_eq!(table.get(1), Some((&b":authority"[..], &b""[..])));
    assert_eq!(table.get(2), Some((&b":method"[..], &b"GET"[..])));
    assert_eq!(table.get(61), Some((&b"www-authenticate"[..], &b""[..])));
    assert_eq!(table.get(62), None);
    assert_eq!(STATIC_TABLE[60], (&b"www-authenticate"[..], &b""[..]));

    // Entry overhead is 32 octets: "a" (1) + "b" (1) + 32 = 34.
    table.insert(b"a".to_vec(), b"b".to_vec());
    assert_eq!(table.size(), 2 + ENTRY_OVERHEAD);
    assert_eq!(table.len(), 1);
    assert_eq!(table.get(62), Some((&b"a"[..], &b"b"[..])));

    // Newest inserted entry is always at index 62.
    table.insert(b"c".to_vec(), b"dd".to_vec());
    assert_eq!(table.get(62), Some((&b"c"[..], &b"dd"[..])));
    assert_eq!(table.get(63), Some((&b"a"[..], &b"b"[..])));
    assert_eq!(table.size(), 34 + 35);

    // Lookup prefers exact match across static and dynamic tables.
    assert_eq!(table.find(b":method", b"GET"), Lookup::Exact(2));
    assert_eq!(table.find(b":method", b"PUT"), Lookup::NameOnly(2));
    assert_eq!(table.find(b"c", b"dd"), Lookup::Exact(62));
    assert_eq!(table.find(b"c", b"other"), Lookup::NameOnly(62));
    assert_eq!(table.find(b"missing", b"x"), Lookup::None);

    // Reducing max_size evicts oldest entries first.
    table.set_max_size(40);
    assert_eq!(table.len(), 1);
    assert_eq!(table.get(62), Some((&b"c"[..], &b"dd"[..])));
    assert_eq!(table.get(63), None);

    // RFC 7541 §4.4: inserting an entry larger than max_size empties the table without error.
    table.insert(b"too-big".to_vec(), b"for-40-byte-table".to_vec());
    assert!(table.is_empty());
    assert_eq!(table.size(), 0);
}

// ---------------------------------------------------------------------------
// Header blocks (RFC 7541 Appendix C.3, C.4 and C.5).
// ---------------------------------------------------------------------------

use crate::hpack::{Decoder, Encoder, Header};

fn list(pairs: &[(&str, &str)]) -> Vec<Header> {
    pairs.iter().map(|(n, v)| Header::new(n.as_bytes(), v.as_bytes())).collect()
}

fn table_of(table: &DynamicTable) -> Vec<(String, String)> {
    table
        .iter()
        .map(|e| (String::from_utf8(e.name.clone()).unwrap(), String::from_utf8(e.value.clone()).unwrap()))
        .collect()
}

fn requests() -> [Vec<Header>; 3] {
    [
        list(&[(":method", "GET"), (":scheme", "http"), (":path", "/"), (":authority", "www.example.com")]),
        list(&[
            (":method", "GET"),
            (":scheme", "http"),
            (":path", "/"),
            (":authority", "www.example.com"),
            ("cache-control", "no-cache"),
        ]),
        list(&[
            (":method", "GET"),
            (":scheme", "https"),
            (":path", "/index.html"),
            (":authority", "www.example.com"),
            ("custom-key", "custom-value"),
        ]),
    ]
}

fn check_requests(huffman: bool, blocks: [&str; 3]) {
    let mut encoder = Encoder::new(huffman);
    let mut decoder = Decoder::new(4096, 16 * 1024);
    let sizes = [57, 110, 164];
    for ((headers, hex), size) in requests().iter().zip(blocks).zip(sizes) {
        let mut block = Vec::new();
        encoder.encode(headers, &mut block);
        assert_eq!(block, unhex(hex));
        assert_eq!(&decoder.decode(&block).unwrap(), headers);
        assert_eq!(decoder.table().size(), size);
        assert_eq!(encoder.table().size(), size);
    }
    assert_eq!(
        table_of(decoder.table()),
        [("custom-key", "custom-value"), ("cache-control", "no-cache"), (":authority", "www.example.com")]
            .map(|(n, v)| (n.to_string(), v.to_string()))
    );
}

#[test]
fn request_blocks_match_rfc7541_appendix_c3_without_huffman() {
    check_requests(
        false,
        [
            "8286 8441 0f77 7777 2e65 7861 6d70 6c65 2e63 6f6d",
            "8286 84be 5808 6e6f 2d63 6163 6865",
            "8287 85bf 400a 6375 7374 6f6d 2d6b 6579 0c63 7573 746f 6d2d 7661 6c75 65",
        ],
    );
}

#[test]
fn request_blocks_match_rfc7541_appendix_c4_with_huffman() {
    check_requests(
        true,
        [
            "8286 8441 8cf1 e3c2 e5f2 3a6b a0ab 90f4 ff",
            "8286 84be 5886 a8eb 1064 9cbf",
            "8287 85bf 4088 25a8 49e9 5ba9 7d7f 8925 a849 e95b b8e8 b4bf",
        ],
    );
}

#[test]
fn response_blocks_with_eviction_match_rfc7541_appendix_c5() {
    let mut decoder = Decoder::new(256, 16 * 1024);
    let first = "4803 3330 3258 0770 7269 7661 7465 611d 4d6f 6e2c 2032 3120 4f63 7420 3230 3133 2032 303a 3133 3a32 3120 474d 546e 1768 7474 7073 3a2f 2f77 7777 2e65 7861 6d70 6c65 2e63 6f6d";
    assert_eq!(
        decoder.decode(&unhex(first)).unwrap(),
        list(&[
            (":status", "302"),
            ("cache-control", "private"),
            ("date", "Mon, 21 Oct 2013 20:13:21 GMT"),
            ("location", "https://www.example.com"),
        ])
    );
    assert_eq!(decoder.table().size(), 222);

    // ":status: 307" evicts the oldest entry, ":status: 302".
    assert_eq!(
        decoder.decode(&unhex("4803 3330 37c1 c0bf")).unwrap(),
        list(&[
            (":status", "307"),
            ("cache-control", "private"),
            ("date", "Mon, 21 Oct 2013 20:13:21 GMT"),
            ("location", "https://www.example.com"),
        ])
    );
    assert_eq!(decoder.table().size(), 222);

    let third = "88c1 611d 4d6f 6e2c 2032 3120 4f63 7420 3230 3133 2032 303a 3133 3a32 3220 474d 54c0 5a04 677a 6970 7738 666f 6f3d 4153 444a 4b48 514b 425a 584f 5157 454f 5049 5541 5851 5745 4f49 553b 206d 6178 2d61 6765 3d33 3630 303b 2076 6572 7369 6f6e 3d31";
    let headers = list(&[
        (":status", "200"),
        ("cache-control", "private"),
        ("date", "Mon, 21 Oct 2013 20:13:22 GMT"),
        ("location", "https://www.example.com"),
        ("content-encoding", "gzip"),
        ("set-cookie", "foo=ASDJKHQKBZXOQWEOPIUAXQWEOIU; max-age=3600; version=1"),
    ]);
    assert_eq!(decoder.decode(&unhex(third)).unwrap(), headers);
    assert_eq!(decoder.table().size(), 215);
    assert_eq!(
        table_of(decoder.table()),
        [
            ("set-cookie", "foo=ASDJKHQKBZXOQWEOPIUAXQWEOIU; max-age=3600; version=1"),
            ("content-encoding", "gzip"),
            ("date", "Mon, 21 Oct 2013 20:13:22 GMT"),
        ]
        .map(|(n, v)| (n.to_string(), v.to_string()))
    );
}

#[test]
fn a_sensitive_field_is_never_indexed_on_either_side() {
    let mut encoder = Encoder::new(true);
    let mut decoder = Decoder::new(4096, 16 * 1024);
    let headers = vec![Header::sensitive(b"authorization", b"Bearer secret"), Header::sensitive(b"x-pin", b"1234")];
    for _ in 0..2 {
        let mut block = Vec::new();
        encoder.encode(&headers, &mut block);
        // Never indexed with the static name "authorization" (23), then a new name.
        assert_eq!(block[0], 0x1f);
        assert_eq!(block[1], 23 - 15);
        assert_eq!(decoder.decode(&block).unwrap(), headers);
        assert!(encoder.table().is_empty());
        assert!(decoder.table().is_empty());
    }
}

#[test]
fn a_table_size_update_leads_the_next_block_and_is_checked() {
    let mut encoder = Encoder::new(false);
    let mut decoder = Decoder::new(4096, 16 * 1024);
    let mut block = Vec::new();
    encoder.encode(&list(&[("x-a", "1")]), &mut block);
    decoder.decode(&block).unwrap();
    assert_eq!(decoder.table().len(), 1);

    // Shrunk to 0 then grown to 100 between blocks: both are sent, lowest first,
    // so the peer evicts everything before the next field.
    encoder.set_max_table_size(0);
    encoder.set_max_table_size(100);
    block.clear();
    encoder.encode(&list(&[("x-b", "2")]), &mut block);
    assert_eq!(&block[..3], [0x20, 0x3f, 100 - 31]);
    decoder.decode(&block).unwrap();
    assert_eq!(table_of(decoder.table()), [("x-b".to_string(), "2".to_string())]);
    assert_eq!(decoder.table().max_size(), 100);

    // Above what our settings allow.
    let mut small = Decoder::new(100, 16 * 1024);
    assert_eq!(small.decode(&[0x3f, 0x46]), Err(Error::TableSizeTooLarge));
    assert_eq!(small.decode(&[0x3f, 0x45]), Ok(vec![]));
    // After a field of the same block.
    assert_eq!(small.decode(&[0x82, 0x20]), Err(Error::MisplacedSizeUpdate));
}

#[test]
fn bad_indexes_short_strings_and_big_lists_are_refused() {
    let mut decoder = Decoder::new(4096, 16 * 1024);
    // Index 0, and one past the (empty) dynamic table.
    assert_eq!(decoder.decode(&[0x80]), Err(Error::InvalidIndex));
    assert_eq!(decoder.decode(&[0xbe]), Err(Error::InvalidIndex));
    assert_eq!(decoder.decode(&[0x7e, 0x01, b'x']), Err(Error::InvalidIndex));
    // A string longer than what is left of the block, a length cut short, a huge
    // length, and one past u64.
    assert_eq!(decoder.decode(&[0x40, 0x03, b'a', b'b']), Err(Error::Truncated));
    assert_eq!(decoder.decode(&[0x04, 0x01, b'a', 0x7f]), Err(Error::Truncated));
    assert_eq!(decoder.decode(&[0x00, 0x7f, 0xff, 0xff, 0xff, 0x0f, b'a']), Err(Error::Truncated));
    assert_eq!(decoder.decode(&[0x00, 0x7f, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0x7f]), Err(Error::IntegerOverflow));
    // A Huffman string with bad padding.
    assert_eq!(decoder.decode(&[0x04, 0x81, 0x00]), Err(Error::InvalidHuffmanPadding));

    // Two fields of 32 + 2 = 34 octets fit in 68 and not in 67.
    let block = [0x00, 0x01, b'a', 0x01, b'b', 0x00, 0x01, b'c', 0x01, b'd'];
    assert_eq!(Decoder::new(4096, 68).decode(&block).map(|h| h.len()), Ok(2));
    assert_eq!(Decoder::new(4096, 67).decode(&block), Err(Error::HeaderListTooLarge));
}

#[test]
fn an_encoded_list_decodes_to_itself_across_many_blocks() {
    let mut encoder = Encoder::new(true);
    let mut decoder = Decoder::new(4096, 64 * 1024);
    encoder.set_max_table_size(256);
    for round in 0..50u32 {
        let headers = vec![
            Header::new(b":method", if round % 2 == 0 { b"GET" } else { b"POST" }),
            Header::new(b":path", format!("/item/{}", round % 7).as_bytes()),
            Header::new(b"x-round", round.to_string().as_bytes()),
            Header::new(b"user-agent", b"rattle"),
            Header::sensitive(b"cookie", format!("id={round}").as_bytes()),
            Header::new(&[0x00, 0xff, b'\n'], &(0..=255u8).collect::<Vec<u8>>()),
        ];
        let mut block = Vec::new();
        encoder.encode(&headers, &mut block);
        assert_eq!(decoder.decode(&block).unwrap(), headers, "round {round}");
        assert_eq!(table_of_raw(decoder.table()), table_of_raw(encoder.table()), "round {round}");
        assert!(decoder.table().size() <= 256);
    }
}

fn table_of_raw(table: &DynamicTable) -> Vec<(Vec<u8>, Vec<u8>)> {
    table.iter().map(|e| (e.name.clone(), e.value.clone())).collect()
}
